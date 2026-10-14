# VIP V2 Control-Plane Integration Goal Ledger

## Goal and authority

- Goal: `VIP V2 Autonomous Control-Plane Integration and Certification`
- Portfolio: `vip-v2-execution-portfolio-20261009-v1`
- H0: `2026-10-11-vip-v2-product-execution-portfolio-root`
- Authorization: user-pasted goal file at `/Users/yusuf/.codex/attachments/f25da1ca-240e-489e-8353-589ebae5ad26/pasted-text-1.txt`; synthetic source/tests, isolated worktrees, local commits/reviews/integration only.
- Prohibited: real grants/revocations/attempts, operational Portfolio writes, READY/admission activation, native worker creation/dispatch, models/media/providers, environment mutation/install, remote push, PR #78 adoption, Gate promotion, canonical-main mutation, destructive Git.
- Expiry: 2026-10-27 23:59 Europe/Istanbul, or earlier completion/revocation/material scope change.

## Immutable anchors

- `origin/main` freshly observed `49da45ed22eaa9e033b28a1882f3bf111a4576e0`.
- Accepted Profile A/A2 input base `9293ac5180f4918826c4f94a3824cea4002aba54`, tree `02d2e56dc0cb0e72ba11d825f45074d6adba174b`.
- Profile A integration `cd93a0c558565449f5fa339d828f880f8153814f`; A2 ancestor `d746055efc70f21c4845ef32f225308bc5833396`.
- F3/F4, B2, A4 and I accepted history is preserved in ancestry; no history rewrite.
- Main shared checkout contains unrelated dirty/untracked state and remains untouched.

## Current integration state

- Controlled integration branch/worktree: `codex/vipv2-control-plane-integration-20261014` at `/Users/yusuf/.codex/worktrees/vipv2-control-plane-integration-20261014/video-intelligence-pipeline`.
- At ledger initialization: HEAD `9293ac5180f4918826c4f94a3824cea4002aba54`; tree `02d2e56dc0cb0e72ba11d825f45074d6adba174b`; clean.
- Profile A/A2 bridge review: `ACCEPT_WITH_LIMITS`, exact candidate above, reviewer `/root/profile_a2_contract`.
- Focused commands observed 2026-10-14:
  - `PYTHONPATH=scripts PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/scripts/test_vip_v2_profile_a_grant_bridge.py` — 29 passed.
  - Same command with `tests/scripts/test_vip_v2_grants.py` — 24 passed.
- Interpreter: Python 3.14.7, pytest 8.3.3. No installation or environment mutation.
- Candidate SSH signature block exists; `git verify-commit` is currently blocked because `gpg.ssh.allowedSignersFile` is unset. Status: `SIGNATURE_NOT_VERIFIED`.

## Design review checkpoint

- Initial Track A/B contract review disposition: `REVISE`.
- Reviewer finding: the bridge result was publicly constructible. Revised plan assigns Track A the bridge files and requires a module-private identity token set only by successful verification and checked by the attempt registry. This is a process-local accidental-forgery barrier only, not a same-process adversary defense.
- Reviewer finding: the single journal event must bind the full `AdmissionIntent` and complete grant context, and atomically include the consumed attempt plus complete lease snapshot.
- Coordinator ruling: journal append validation will use one observed `RefSnapshot` for head, entries and content construction, avoiding inconsistent multiple reads before expected-head publication.
- Track B output is a measured local Git/worktree record; supplied `NativeObservation` remains `MATCHED` and `grant_eligible=False`.
- Revised contract review: `ACCEPT_WITH_LIMITS` for plan commit `c9355ca9489e65d6aec650842b265f68d62a6e90` (tree `fda1cc42185804ab989439b5bcfbae0067bd3df6`), reviewer `/root/vipv2_track_ab_contract_review`.
- Reviewer added that Track B must compare measured facts against explicit externally expected commit/tree/ref inputs; it must not infer expected identity from its measured repository.
- Source writing may now begin within the exact path leases below.

## Task registry

| Task | State | Exact scope | Dependency / next action |
|---|---|---|---|
| C Profile A→A2 bridge contract | ACCEPT_WITH_LIMITS | `9293ac5`; four-path delta | Reuse; attempt is bound but not consumed. |
| A durable attempt consumption | ACCEPT_WITH_LIMITS / INTEGRATED | candidate `3974b4c6558ebb8620b9ba01d6871dca0e37cf25`, tree `aea35c7eb8593f990f142b29b7e647534dc3afae`; independent reviewer `/root/attempt_registry_review`; integration merge `38e2a8ab6e906dcc6dbb5755abc01fced3c931a8` | Eight-path scope verified; root reran four separate focused modules, 46 passed total. Limitations remain local synthetic journal, no READY/operational authority, whole-state rollback/direct-writer/ABA gaps. SSH commit signature present; verification unavailable because allowed-signers configuration is absent. |
| B measured Git/worktree binding | ACCEPT_WITH_LIMITS / INTEGRATED | original candidate `082994dd0000e128289c91e1e9a76e36d62eba8a` REVISE; repaired candidate `8cbe3a6b9ca4a4b9949b01645bdc223724211ad8`, tree `92b039dc2ed65b151ab0a8865c31cd3b897776dd`; reviewer `/root/git_source_binding_review_r2`; integrated merge `6591c6f69abbdae857b7891f1c1560d174e8eefc` | Two-path scope and 16 focused tests verified. Reviewer accepts with limits: `expected_source_identity` is echoed caller input, not measured; consumers must use commit/tree facts; TOCTOU root disappearance may raise. `grant_eligible=False`, native evidence absent. |
| D A4/I integration | ACCEPT_WITH_LIMITS | exact candidate `4f86cfcbfc3f072c193be2ca6b2f32ee0bad5921`, tree `0dacef0b246dcfd3aeb77a09ad5eb30ea2ac4c2a`; reviewer `/root/final_vipv2_integration_review` | Five-path exact review accepted with limits. A4 checks Profile A provenance/labels/scope and measured Git commit/tree before one local attempt/lease append, returning candidate/refusal only. I keeps attempt binding false and remains nondispatch. |
| E negative final verification | ACCEPTED_FOR_CURRENT_FRONTIER | final source candidate above; eight focused modules individually invoked | Root independently ran 153 passing tests: admission 51, control_entry 16, attempt_registry 5, git_source_binding 16, Profile A bridge 30, journal 6, lease_registry 5, grants 24. All in project venv with plugin autoload disabled. |

## Path/resource leases

- Root is sole integration owner for A4/I files specified in the plan.
- Track A and Track B use separate named branches and clean worktrees at the exact same base. Contract review has accepted the plans with limits.
- One worker owns each assigned set; no child delegation.
- Resource: lightweight CPU only; no HEAVY_CPU, MPS or FFMPEG allocation needed.
- Active in-process child identities: `/root/vipv2_attempt_consumption` (A), `/root/vipv2_git_source_binding` (B). Each was given the exact branch/worktree/path lease and Luna Medium model policy; both started from `38b1f470531b2b80f32e000f3dd955cfd89a1c66` after the plan review.

## Evidence and limitations

- Profile A labels remain `LOCAL_OS_CLOCK_ASSUMED`, `LOCAL_CONSISTENCY_ONLY`, `WHOLE_STATE_ROLLBACK_NOT_CERTIFIED`.
- Attempt ID is signed-scope bound but not durable single-use absent Track A.
- Git source identity must be measured from local Git; native project/thread/worktree assertions remain only matched evidence.
- GitRefStore expected-object-ID CAS does not prevent ABA reset to a prior OID or independent direct-ref writers.
- No real grants, Portfolio refs, admission, READY or dispatch have been used.

## Progress checkpoint — 2026-10-14

- Root integration branch advanced by merge commit `38e2a8ab6e906dcc6dbb5755abc01fced3c931a8`, tree `b2bf40c730c4447a38f2beefb9e27117798f6579`, preserving Track A commit as second parent. The merge contains only the reviewed eight Track A paths relative to its prior root HEAD.
- Track A independent disposition is `ACCEPT_WITH_LIMITS`; reviewer did not run tests. Root independently ran the four allowed single-file commands: attempt registry 5 passed; journal 6 passed; lease registry 5 passed; Profile A bridge 30 passed.
- Track B's first exact review is `REVISE`; findings and repair assignment are recorded above. Its first candidate remains preserved and is not integrated.
- Track B repair received `ACCEPT_WITH_LIMITS`; root reran its single focused module, 16 passed. The accepted commit is preserved as a merge parent in root integration history. Its caller-supplied `expected_source_identity` field is not a measured fact and will not be consumed as provenance.
- A4/I integration contract review is `ACCEPT_WITH_LIMITS`. Track D uses only the root-owned two source/test pairs. The A4 method refuses before registry call on invalid bridge, identity, time, authority or lease input; it measures Git internally, ignores `expected_source_identity` as provenance, and returns a candidate only after the registry returns the actual append head.
- TDD observed intended RED: the new composition test failed because the A4 Profile A composition entry point did not exist; an additional measurement-error case exposed exception escape and passed after fail-closed refusal handling.
- Final focused pass 2026-10-14: 153 passed across eight individually invoked modules (51 + 16 + 5 + 16 + 30 + 6 + 5 + 24). No package/environment mutation, network, production state, or broad suite was used.
- At this progress checkpoint Track D review was pending; it was later closed by the exact-candidate ACCEPT_WITH_LIMITS recorded in the final candidate section below. Existing A4 remains advisory only; I remains nondispatch; no live admission/READY state exists.

## Final candidate and review checkpoint — 2026-10-14

- Final source candidate at this checkpoint: commit `4f86cfcbfc3f072c193be2ca6b2f32ee0bad5921`, tree `0dacef0b246dcfd3aeb77a09ad5eb30ea2ac4c2a`, parent `7d90108e431eab41fb5512cf0adc4c1a88523658`.
- Exact final delta: `scripts/vip_v2_portfolio/admission.py` blob `efafb419d103dcedfe71f3d90c7fdefbf39663ce`; `scripts/vip_v2_portfolio/control_entry.py` `019bfeb5d4dfcf231c4f5581ff81867ed75963a7`; `tests/scripts/test_vip_v2_admission.py` `f83247114ea68f961568f9e0a35625923fdd4e3f`; `tests/scripts/test_vip_v2_control_entry.py` `3d654b91496f418c73fa5041c4f0d3a8d817e6e2`; this ledger `4fb084cc0297b520324d836e4f3539a93892415b`.
- Independent exact-candidate review `/root/final_vipv2_integration_review`: `ACCEPT_WITH_LIMITS`; reviewer ran no tests. The 153 passing focused test executions were run by the root as itemized above.
- Commit has an SSH signature block; local verification is `SIGNATURE_NOT_VERIFIED` because `gpg.ssh.allowedSignersFile` is unconfigured/missing. Signing configuration was not changed.
- Final limitations preserved: local OS clock is assumed, Profile A is local consistency only, whole-state rollback is not certified, authority/lease inputs remain claims, direct ref writers/ABA remain outside protection, native host binding is not authenticated, I cannot READY/build/dispatch, and no production operation occurred.
- Six refinement checkpoints concluded: source/object reality reconciled; scope held synthetic; A/B lanes dependency-safe; replay/trust/source-binding risks challenged; tests/reviews used separate isolated lanes and lightweight CPU; final exact review accepted with limits.

## Owner ruling — enforce actual parallel execution — 2026-10-14

- Owner correction received from `/Users/yusuf/.codex/attachments/8b10c328-da84-462b-8125-8782a4280aba/Pasted text.txt`. It applies to this existing Goal only; Portfolio/H0, source/test authority, expiry, prohibitions, and sole integration ownership are unchanged.
- Governing scheduling sources re-read: `THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `SUBAGENT_LANE_PROTOCOL.md`, `MAIN_AGENT_SYNC_PROTOCOL.md`, and `resource-policy-v5.yaml`. Independent READY lanes are to be dispatched together and refilled as they terminate; the stock sequential subagent-driven loop is not the scheduler.
- Current terminal reconciliation: Track A `vipv2_attempt_consumption` (`/root/vipv2_attempt_consumption`) completed at candidate `3974b4c6558ebb8620b9ba01d6871dca0e37cf25`; Track B `vipv2_git_source_binding` (`/root/vipv2_git_source_binding`) completed at repaired candidate `8cbe3a6b9ca4a4b9949b01645bdc223724211ad8`; Track C contract inspection `/root/vipv2_track_c_contract` completed; Track D review `/root/a4_i_integration_contract` completed. Each is terminal and is not being re-dispatched. Exact child spawn/first-work/completion timestamps, actual overlap interval, native thread IDs, and effective model metadata are not exposed by the current child registry/output; no concurrency claim is made from task count or completion order.
- At this ruling checkpoint, active implementers `0`, active read-only reviewers `0`, and active additional execution roots `0`. Peak simultaneous agents and observed overlapping intervals are `NOT_OBSERVED`. These are lifecycle-observation gaps, not evidence that parallel dispatch is technically unavailable.
- Current tool inspection: the collaboration subagent dispatch surface is available; the native `create_thread` wrapper is exposed; the repository project inventory resolves `Video Intelligence Pipeline` to local project ID `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`. No new root or child was launched in this checkpoint because A, B, and C are already terminal, and the remaining action is the coordinator-owned single-writer ledger/branch closeout. Re-launching those tasks would be duplicate work. No other distinct READY task within the remaining authorization was found.
- Exact current blocker to a fresh concurrent wave: **no independent READY work remains in this Goal frontier**. This is a frontier-exhaustion/duplicate-prevention decision, not a native-thread or subagent capability failure. The current source/test candidate is complete and independently reviewed; no sibling source writer is admitted for closeout.
- The terminal worker records available in this conversation are in-process subagent identities, not native Codex root IDs. No fresh native root creation, concurrent root execution, or overlap was verified in this correction turn. Native root creation remains available for a future distinct authorized READY task, but persistent/background scheduling is not established.
- Worktree administration remained serialized; sibling worktrees/refs were not altered. No additional source/test work, tests, operational state changes, remote push, or canonical-main mutation occurred for this ruling.

## Recovery instructions

Verify this branch/worktree and exact HEAD before continuing. Reconcile worker commits/reviews against the path leases in the plan; do not redispatch terminal tasks. Integrate only reviewed exact candidates via the coordinator branch. Refresh `origin/main` at the end; do not push or mutate main.

## Immediate parallel-execution correction — observed dispatch and reconciliation — 2026-10-14

- Owner correction received from /Users/yusuf/.codex/attachments/8b10c328-da84-462b-8125-8782a4280aba/Pasted text.txt. This newer ruling supersedes the previous checkpoint's decision not to create native roots. It authorizes up to two additional isolated native execution roots and concurrent subagent fallback, while leaving source/test authority, expiry, prohibitions, and sole integration ownership unchanged.
- Start-of-turn fetch completed. origin/main remained 49da45ed22eaa9e033b28a1882f3bf111a4576e0. The shared checkout remained on integration/h3-a07-verified-adoption-20261005 at 98ce26c71cb0776027a3431d18df27bedcb3ffff, with pre-existing dirty/untracked state preserved. The controlled integration worktree is /Users/yusuf/.codex/worktrees/vipv2-control-plane-integration-20261014/video-intelligence-pipeline, branch codex/vipv2-control-plane-integration-20261014, clean at this checkpoint before this ledger append, HEAD 26c021798b661d183071ba6c3ed2fe8471202b20, tree 2557230ca349bc672c3751f1a759335225f2d0ee.
- Current project inventory resolved Video Intelligence Pipeline to project ID 1c15c3b9-5df2-46fb-9d3b-285b8c2189ee, local Git project at /Users/yusuf/Repos/video-intelligence-pipeline. Current create_thread wrapper supports project targets, environment.type=worktree, startingState.branchName, model and reasoning fields; current model catalog exposes gpt-6-luna with medium reasoning. Effective model metadata remains unavailable from worker threads.

### Native execution-root attempts

- Root A (H3-E02 binding preflight): native thread 01a13818-a6a2-7f72-b523-9719decef530, first turn 01a13818-aa6b-7722-8e04-b4d36cc5f39f, created/started epoch seconds 1791942502/1791942503, completed 1791942521 (18.760 sec). App inventory reports the expected project ID. Worktree /Users/yusuf/.codex/worktrees/fda9/video-intelligence-pipeline was separate and clean at exact base 49da45ed22eaa9e033b28a1882f3bf111a4576e0 / tree b81f7cc71188fa8979eca5dd6c3aa651f38ae710, but detached instead of requested branch codex/vipv2-atlas-h3-e02-reconcile-20261014. Result BLOCKED_BINDING; worker stopped without inspecting source, tests or mutating refs.
- Root B (H3-C03 binding preflight): native thread 01a13819-b833-7972-80fc-0958dafdc3b0, first turn 01a13819-bdb9-7892-b56d-ceeada35d1ae, created/started epoch seconds 1791942572/1791942573, completed 1791942580 (7.447 sec). Worktree /Users/yusuf/.codex/worktrees/8d2d/video-intelligence-pipeline was separate and clean at the same exact detached origin/main base/tree, not requested branch codex/vipv2-atlas-h3-c03-reconcile-20261014. Worker could not confirm project identity within its first-turn environment; Codex inventory showed project attachment. Result BLOCKED_BINDING; worker stopped before source/receipt inspection or mutation.
- These two native threads are distinct fresh native executions, not forks or in-process subagents. Their turns did not overlap: Root A completed at 1791942521; Root B started at 1791942573. Native root creation is supported; named-branch binding by the current create_thread worktree path is not verified and failed this admission check. Preserve both diagnostic worktrees; do not repair or send them write turns.

### Concurrent subagent fallback and task outcomes

- In response to the verified native binding failure, four distinct READ-ONLY lanes were dispatched: /root/attempt_candidate_verify (A carryover), /root/git_binding_candidate_verify (B carryover), /root/a2_a4_i_integration_audit (C contract review), and /root/atlas_next_frontier_audit (frontier check). Requested model/reasoning: GPT-6 Luna / medium. All completed; each reports tests executed NONE, source writes NONE.
- A and B were already complete, independently reviewed candidates; rebuilding them would be duplicate work. A: attempt-consumption commit 3974b4c6558ebb8620b9ba01d6871dca0e37cf25, tree aea35c7eb8593f990f142b29b7e647534dc3afae, eight exact paths recorded in the reviewer handoff; independent /root/attempt_registry_review disposition ACCEPT_WITH_LIMITS, reviewer ran no tests; implementer reported 46 focused passes across four separately invoked files. Integrated descendant 38e2a8ab6e906dcc6dbb5755abc01fced3c931a8, later included through current control-plane HEAD. Limitations: local synthetic journal only, whole-state rollback, external direct writers and ABA not prevented; no operational authority.
- B: measured Git binding candidate 8cbe3a6b9ca4a4b9949b01645bdc223724211ad8, tree 92b039dc2ed65b151ab0a8865c31cd3b897776dd, parent 082994dd0000e128289c91e1e9a76e36d62eba8a; exact two paths/blobs recorded in handoff. Independent reviewer /root/git_source_binding_review_r2 accepted with limits; implementer reported 16 focused passes. Integrated descendant 6591c6f69abbdae857b7891f1c1560d174e8eefc, included through current control-plane HEAD. Native observations remain MATCHED; grant_eligible=False; the caller-supplied expected identity is not itself measured evidence.
- C independently verified Profile A/A2 9293ac5180f4918826c4f94a3824cea4002aba54, A4 4f86cfcbfc3f072c193be2ca6b2f32ee0bad5921, current control-plane descendant 26c021798b661d183071ba6c3ed2fe8471202b20, and synthetic I 1fddb8aec2445776e8c90fd609e598154f4fde50. Existing A4 exact review is ACCEPT_WITH_LIMITS; reviewer executed no tests; the ledger's 153 focused passes are implementer/root evidence. I remains nondispatch with attempt binding false.
- New A4 repair lead: evaluate_profile_a_admission uses binding.resolved_at when checking authority/lease freshness, so an unused binding could be consumed after those caller-provided claims expire while still comparing against the earlier time. This is a read-only finding, not yet a repair or authority expansion. Candidate follow-up test: expired-at-consumption authority/lease claims must refuse before journal append. The present C lane was read-only; no source/test files changed.
- D reported that the mutable Remaining Work Atlas and related controller/progress files in the shared checkout are dirty candidate state and that H3-E02's last reconciliation remains dirty/failed with an open bootstrap Problem. Independently reconciling the H3 snapshot: A01-A04, A06-A07, B01-B05, C01-C02, D01/D03/D04, E01 and F01 are marked verified in that dirty snapshot; A05 is parked with H3-A05-SOURCE-001; C03 and E03 are dirty by contract delta; E02 is only nominally READY but its prior packet preflight failed (STALE_IN_FLIGHT) and Problem remains open; C04/C05, E04/E05, F02/F03 and G nodes remain planned or hard-dependent. No second READY H3 task was established. The VIP V2 operational DAG/manifest is a separate structure and is not used to deny the Goal's local synthetic H3 authority.
- A simultaneous list_agents snapshot after the four read-only dispatches observed three of the new lanes running at once (attempt_candidate_verify, a2_a4_i_integration_audit, atlas_next_frontier_audit); the remaining lane had already completed. Thus concurrent subagent execution was directly observed at one snapshot (at least three simultaneous). Spawn/first-work/completion timestamps are not exposed by the collaboration tool, so exact overlap duration and total peak beyond that snapshot are NOT_OBSERVED.
- At ledger write time all four read-only lanes were terminal; active implementers 0, active read-only reviewers 0, active native roots 0. No candidate source/tests were created, no tests were run for this wave, and no source candidate was integrated. Two native roots were created but neither passed branch binding, so native-root overlap was NO.

### Current next action / limits

- Do not redispatch A or B. Do not send a write turn to either blocked native root. Preserve original accepted commits and dirty shared state.
- Recompute the Remaining Work Atlas from current overlays, Problems, exact dependencies and accepted receipts before any next H3 build. Do not treat the nominal E02 READY field as admissible until its failed preflight/Problem is reconciled under its actual packet authority.
- The newly found A4 freshness issue requires a distinct exact write assignment/path/resource lease before repair; no repair was performed in this READ-ONLY correction wave. Keep Profile A/A2/A4/I nonoperative; no real owner grant, admission, READY, CAS, dispatch, remote push, PR adoption, Gate promotion or main mutation occurred.

### H3-A05 replacement-lane reconciliation

- A fresh exact-candidate read-only check found candidate `805dfc07c5813a44d2ae211622f59edc3bf3f704`, tree `4f9437b53f99e53d73a7678a863c812f5e59b23a`, A04-descended from `56e6b975840a067c9ee66e15086d24d1a660d78e`. Local untracked candidate-bound artifacts report `VERIFIED_PASS` (346 tests) and `A05_VERIFIED_ADOPTED`; no distinct final-candidate independent-review artifact was found, and an untracked source-integrity Problem remains open. These are conflicting local evidence, not a clean acceptance/reconciliation state.
- Independent lineage/authority audit confirms H3-A05 is `PARKED`, controller state `NO_READY_H3_OWNER_BOUNDARIES_REMAIN`, Problem `H3-A05-SOURCE-001` is `OPEN_SOURCE_INTEGRITY_RECONCILIATION_REQUIRED`. Frozen A05 Core read scope includes `src/gate0/feasibility/macos_stage_b_evidence_seal.py` and `tests/gate0/unit/test_evidence_seal.py`; both are absent from exact A04 candidate `56e6b975...` (tree `ec8b1237...`) and authorized predecessor base `23662520...` (tree `ae06de28...`), but present in A05 candidate as blobs `aa10f5fb0cc26cafa018bdc1808bc7caf178ad37` and `518506fc74fabe5770cd6d45e64b552f8384c6ef`.
- Existing owner authorization `OWNER-AUTHORIZATION-G0-SUCCESSOR-2026-10-03` (authorization file blob SHA256 `ce17ee6c3bc4952c48c308fbf6789a0a20bb329674e120c3b4e84c4aadecb6f6`) allows A05 implementation/verification and candidate reuse only if exact bound evidence, no invalidating delta, and current preflight/controller reconciliation pass. The open Problem means reuse conditions are not established. `OWNER-AUTHORIZATION-H3-A04-V1.0.1-2026-10-04` does not authorize repairing A05 read scope; no artifact for the referenced `AUTHORIZE_AREA_A_SUCCESSOR_PREDECESSOR_LINEAGE_EXECUTION` was found.
- Disposition: A05 is not READY and is not dispatched. Candidate presence, A04 ancestry, or local adoption/verification artifacts do not resolve the predecessor read-scope gap. Next owner action, if selecting A05, is a narrow decision naming authenticated origins for both paths or an explicit lineage/read-scope exception; then reconcile the conflicting local receipt/Problem and obtain exact-candidate review as required. No source/test edits or tests were performed.
