# Codex Personal Product Campaign Ledger

| Package | Authorization | Status | Evidence pointer |
|---|---|---|---|
| CP00 — Bootstrap, preservation and repository succession | `VIP-RUL-385`, accepted by `VIP-RUL-386` | Closed | [RECOVERY_AND_BASELINE.md](RECOVERY_AND_BASELINE.md), local preservation checkpoint recorded there |
| CP01 — Personal-use authority simplification | `VIP-RUL-386` through `VIP-RUL-394` | Closed for engineering scheduling with permanent deviations and transferred reliability requirements; real EG2 runtime remains NOT_OBSERVED | [CP01 plan](../../superpowers/plans/2026-12-19-cp01-personal-runtime-authority.md), [acceptance matrix](CP01_ACCEPTANCE_MATRIX.md), [CP01 F02/CP02 checkpoint](CP01_F02_AND_CP02_DESIGN.md), [CP01-DEV-001](CP01-DEV-001_LIVE_SESSION_BUDGET_EXCEEDED.md), [CP01-DEV-002](CP01-DEV-002_UNAPPROVED_TEST_DEPENDENCY_NETWORK_ACCESS.md) |
| CP02 — Durable runtime independence | `VIP-RUL-393`–`VIP-RUL-395` | Closed with T12 PARTIAL, T20 NOT_OBSERVED, and lock reproducibility limitation retained | [CP02 implementation plan](../../superpowers/plans/2026-12-19-vip-cp02-versioned-runtime-implementation.md), [progress matrix](CP02_IMPLEMENTATION_PROGRESS.md) |
| CP03 — Baseline regression remediation | `VIP-RUL-391` and `VIP-RUL-392` | Closed by `VIP-RUL-392`: exact eight 8/8, selected baseline comparison 28F/36P, candidate targeted selection 68/68 with documented `--import-mode=importlib` | [CP02/CP03 preparation](CP02_CP03_PREPARATION.md) |
| CP04 — Concurrent Desktop and MCP | `VIP-RUL-395` + `VIP-RUL-396` | Detailed design accepted as hypothesis; complete model-free prototype waves authorized; production implementation pending | [CP04 detailed architecture and prototype evidence](CP04_DETAILED_ARCHITECTURE.md), [executable plan](../../superpowers/plans/2026-12-19-vip-cp04-model-owner-architecture-and-prototype.md) |
| CP05 — General-purpose library management | `VIP-RUL-395/396` | Read-only capability mapping continues; implementation and actual folder indexing not authorized | [CP04 detailed architecture and CP05 findings](CP04_DETAILED_ARCHITECTURE.md) |
| CP06 — Durable application delivery | Future ruling required | Not started | — |
| CP07 — Comprehensive audit | Future ruling required | Not started | — |
| CP08 — Remediation and integrated qualification | Future ruling required | Not started | — |

## Branch anchors

- Base commit/tree: `f2829156b3250fdd2138636664ad9a2f1377114d` / `cdf07bf0da9504242c6af73e6abfb31cf20b080c`.
- Campaign branch: `codex/vip-personal-product-completion-20261219`.
- Worktree: `/Users/yusuf/.codex/worktrees/vip-personal-product-completion-20261219`.
- No production changes are included in CP00.

## CP00 durability receipt

- Bootstrap commit/tree: `e9af58b4b4248d35b44f4e6a2b4af354e06d7896` / `4d59c64ab470f859acb8afea076d0d37ef7aa9e1`.
- Pushed branch: `origin/codex/vip-personal-product-completion-20261219`.
- Post-push fetch observed the exact same commit and tree on the remote.
- `origin/main` and local `main` remained `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` / `149c5ecf218c331f9f3bc3bc8aad684727208475`.
- Antigravity and backup refs both remained `f2829156b3250fdd2138636664ad9a2f1377114d` / `cdf07bf0da9504242c6af73e6abfb31cf20b080c`.
- Feature-worktree verifier: PASS with one unrelated `reference-pack` source/map `NOT_OBSERVED` skip; source-authorization enforcement reported `DISABLED_BY_OWNER` as required.
- High-confidence staged secret scan: no matches. Tests were not run for this documentation-only package.

## Verification and durability

CP00 is documentation-only on the campaign branch. Before push, the main-agent sync, workspace verifier, secret audit and non-force fast-forward push checks are recorded in [RECOVERY_AND_BASELINE.md](RECOVERY_AND_BASELINE.md). Remote branch identity is recorded there after push.

## Open blockers and questions

- No implementation blocker is currently known. CP01 implementation scope and acceptance criteria await the Principal Architect's ruling.
- Native independent-thread launch could not be confirmed as compatible with the repository's required exact project/worktree/base binding. CP00 investigations were performed read-only by the controller; no subagent was substituted for a native Portfolio root.
- The local RC01 launcher currently refers to the historical Antigravity worktree. This is a confirmed CP02 target, not a production change authorized by CP00.

## VIP-RUL-386 disposition

CP00 accepted and closed. CP01 is authorized under an explicit `PERSONAL_LOCAL` mode, preserving historical contracts; RUL-388 extended acceptance through T30 and RUL-389 through T38. RUL-390 recorded `CP01-DEV-001`: 5 session attempts (maximum 3), 4 model loads (maximum 3), 5 text embeddings (maximum 12), 3 successful sessions, 2 failed sessions. RUL-391 requires and records `CP01-DEV-002` for the prior public test-dependency registry request. CP01 T01–T17 now match the Architect's exact map; generated subprocess tests exercise the registered-worker stop path; integrated blocked-native execution remains NOT_OBSERVED because the production personal opener has no registered worker. Focused Python tests now pass 134, selected integration Python tests pass 68, and `xcrun swift test` passes 347 with 7 skipped. CP01 remains active pending Architect review of the integrated stop gap and final packet. No further real-model sessions or package downloads are authorized. CP03-A/B/C test-only fixes are authorized and verified. CP02 remains at design preparation only.

## VIP-RUL-392 continuation

RUL-392 approved process-isolated PERSONAL_LOCAL model execution using existing session worker teardown; CP03 was explicitly closed; CP02 bounded runtime design was released. This status was superseded by RUL-393/394 below.

## VIP-RUL-393 disposition

RUL-393 closed CP01 for engineering scheduling with CP01-DEV-001 and CP01-DEV-002 retained permanently. F02 core process-isolation architecture was accepted; abrupt parent death/orphan prevention and continuous resource enforcement transferred to CP04, installed-runtime integration to CP02, network containment to integrated qualification, transient concurrent-budget test failure to CP07, and actual supervised EG2/MPS qualification to CP08. The versioned user-owned source-release architecture was approved and CP02-A through CP02-E plus CP02-T01–T25 were authorized. Read-only CP04 architecture investigation was also authorized. No live model execution, downloads, privileged install, RC01 activation, destructive cleanup or canonical-main change was authorized.

## VIP-RUL-394 disposition and recovery checkpoint

RUL-394 accepted `c63c8e6c64120e06713d5d023ed7efbd0546b52a` / tree `cd7b9c3a17aa215a1dbabbcbc6bc8e3da7b0a476` as the campaign anchor, confirmed CP01/CP03 closed and CP02 implementation authorization active. The additional production-opener generated worker test was accepted as supplementary F02-R03 evidence. It did not close transferred CP04/CP02/CP07/CP08 reliability and qualification requirements.

Before continuing CP02, the interrupted uncommitted work was preserved outside the checkout (excluding `.build`, `__pycache__`, and `.pyc` generated output):

- `/tmp/vip-cp02-recovery-c63c8e6/tracked.patch` SHA-256 `0d96463631321ad55e3d5e5522ff775159b457e4d590dcc3274419db6c4f3dd6`.
- `/tmp/vip-cp02-recovery-c63c8e6/untracked.tar.gz` SHA-256 `05c9f3c80065b45395b1282ad4374587283af63c97880808efb077e5c1f07af9`.
- The archive includes the untracked builder/resolver/launcher source, generated tests, implementation plan, progress matrix and CP04 preliminary analysis. The tracked patch captures the two Desktop Swift files. No credential/private-key matches were found; the literal `sk-...` in the generated test is a fake secret fixture used to assert rejection.

The CP02 files remain in the worktree and have not been certified. Their inventory and contract reconciliation are in the next checkpoint section of this ledger. No hard reset, worktree removal, force push, real model call or package installation occurred.

## Controller state — VIP-RUL-394

```yaml
latest_principal_architect_ruling: VIP-RUL-394
accepted_engineering_anchor: c63c8e6c64120e06713d5d023ed7efbd0546b52a
closed_packages: [CP00, CP01, CP03]
active_implementation: [CP02]
active_read_only_investigation: [CP04]
pending_packages: [CP05, CP06, CP07, CP08]
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
```

On every resume, reconcile this record with the live Architect conversation and remote Git checkpoint before proceeding.

## CP02 implementation checkpoint (candidate `b94fc0ed`)

CP02 implementation commits on the authorized campaign branch are `16c802392ba732c29cef104266ed2ae4b97445a1`, `ad7bd68597872f331eff995e51e71858be2ae2c9`, `30d235cf0c6d060e20d7ce218c45066078c949e3`, and `b94fc0edcef2b6058a00dc29995327165899fee3` (tree `ed3460292c1c5917b6f33b2618b6984850ea0224`). The source-release candidate was built from `30d235cf` / tree `e0eb491c0c4b4d8e6583994b9a0c9164a35a570b`; exact inventory, staged launch, dependency and preservation evidence is in [CP02_IMPLEMENTATION_PROGRESS.md](CP02_IMPLEMENTATION_PROGRESS.md). A generated environment fingerprint is [CP02_ENVIRONMENT_FINGERPRINT.json](CP02_ENVIRONMENT_FINGERPRINT.json).

The CP02 fixture subset passed 17 tests; `xcrun swift test` passed 349 tests with 7 skipped and 0 failures. The release was activated and then rolled back in isolated temporary workspaces; Desktop bridge help and full model-free MCP stdio initialization/tool discovery succeeded from an installed release. No Owner runtime activation, RC01 modification, model load, package install/download or privilege use occurred. T20 existing library/index before-after identity remains NOT_OBSERVED. Native historical pilot launch and actual model loading remain NOT_OBSERVED.

Independent native source review lane `01a28e50-7455-7ae3-8761-08e8544e124f` (GPT-6 Luna Medium; isolated detached worktree at exact `b94fc0ed`/`ed346029`) completed targeted follow-up inspection. It found no confirmed must-fix defect in the reviewed release runtime/launcher/Desktop source slice and withdrew its initial activation finding. Same-UID staging/store custody risks and injected pointer-replacement failure remain NOT_OBSERVED. See [CP02_INDEPENDENT_REVIEW.md](CP02_INDEPENDENT_REVIEW.md); no review files were authored by the reviewer.

## VIP-RUL-395 disposition

RUL-395 accepts CP02 for engineering scheduling with T12 PARTIAL and T20 NOT_OBSERVED retained, accepts reuse of the existing combined Python environment with lock reproducibility drift, and records that the installed native GUI and retrieval workflow were not observed. CP02-R01 (model references) and CP02-R02 (library/index preservation) transfer to CP06/CP08; CP02-R03 (GUI workflow) to CP06; CP02-R04 requires CP06 to build and verify from its exact frozen candidate; CP02-R05 pointer-replacement failure injection goes to CP06 or CP07. The contradictory historical CP02 status in `CP02_IMPLEMENTATION_PROGRESS.md` must be superseded by its appended RUL-395 closure section.

CP04 is active. RUL-395 authorizes detailed architecture design and bounded reversible model-free local IPC prototypes in isolated temporary user-owned directories, including P01–P18, but does not authorize a persistent product service. No real EG2/MPS, package downloads, protected archive access, Owner activation, RC01 modification, client-config automation, privileged launchd, TCP or external service. The design must resolve both orphan prevention and independent termination of blocked native work. CP05 has read-only architecture investigation authorization only; no production implementation or real folder indexing.

CP04 detailed-design packet and executable prototype plan are in [CP04_DETAILED_ARCHITECTURE.md](CP04_DETAILED_ARCHITECTURE.md) and [CP04 model-owner plan](../../superpowers/plans/2026-12-19-vip-cp04-model-owner-architecture-and-prototype.md). Initial generated P11/P12 lifecycle probe: `/tmp/vip_cp04_lifecycle_probe.py`, SHA-256 `9b05dd7dedb224a476066d907b6cede80fff32c353085f6e087056303b3e7bf0`; worker-held `flock` remained held during blocked fake work, was released after live-controller termination, and an independently watched controller pipe EOF caused an orphaned generated worker to exit after controller SIGKILL. No real/native/MPS operation. P01–P10, P13–P17 and full P18 remain NOT_RUN. Targeted CP05 findings distinguish immutable snapshot/search from missing folder-to-index UI/acquisition; no folder was accessed.

This checkpoint's source is documentation and generated-workflow evidence only. `git diff --check` passed. `scripts/verify-workspace.sh --feature-worktree` passed with one external reference-pack source/map check SKIPPED/NOT_OBSERVED; source-authorization enforcement was DISABLED_BY_OWNER; high-confidence tracked secret scan had no matches. The exact accepted anchor for this turn was `692ad916615877d9ca98a690f6fc32cdd231aaba` / `f9d0bc27200ec4c0c5cce9e39acf6be8e7ad6696`; local campaign, fetched remote campaign and trees matched at start; canonical local/origin `main` both remained `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`.

```yaml
latest_principal_architect_ruling: VIP-RUL-395
accepted_engineering_anchor: 692ad916615877d9ca98a690f6fc32cdd231aaba
closed_packages: [CP00, CP01, CP02, CP03]
active_implementation: []
active_architecture_and_model_free_prototyping: [CP04]
active_read_only_investigation: [CP05]
pending_packages: [CP06, CP07, CP08]
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
production_model_owner: NOT_AUTHORIZED
```

## VIP-RUL-396 disposition and active execution state

RUL-396 accepts the CP04 design direction for experimental development only: two independent clients over private local IPC, an authoritative lifecycle controller/scheduler, and one isolated resident model worker holding the resource lock. Production topology remains unselected until adversarial lifecycle evidence is complete. The leading candidate is controller + worker-held lock + worker-side parent-death mechanism; if native blocking prevents that watchdog from progressing, evaluate a minimal independent watchdog or supported user-level supervision. A persistent service, launch agent, privileged configuration, actual model/MPS, downloads, Owner-facing activation, archive folder access, and indexing remain unauthorized.

Binding experiment constraints: use `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` unchanged; distinguish cooperative blocking, non-cooperative blocking with Python scheduling, native blocking that prevents Python thread progress, startup death and active-work death; verify lock acquisition before construction, descriptor inheritance, controller inability to release the lock, no replacement acquisition before worker death, and independent process termination; one lifecycle termination authority only; no automatic replay of interrupted requests. Run P01–P18 in waves A (ownership: P10–P12/P18), B (admission: P01/P02/P09/P13/P16), C (client: P03–P08), D (reliability: P14/P15/P17), E (selected integrated stress). Add adversarial cases P01-A, P10-A/B, P11-A, P12-A, P13-A/B, P15-A/B, P16-A, P17-A/B and P18-A/B. At least 20 iterations for startup races, controller-death recovery, and lock handoff on the selected topology; retain all failures and report sample counts, median, maximum and relevant distributions. Generated allocation must use a conservative ceiling; no system-wide exhaustion. Exact MPS allocation may remain unobservable.

The campaign branch is `codex/vip-personal-product-completion-20261219`, current accepted pre-experiment anchor `08926d9420a465501e031cac93c4fc697f983ea8` / `5fd418048650e2b8ebe7f56d2bfc708fd6333f6e`. `origin/main` remains `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`; the pre-existing untracked `apps/macos/VIPDesktop/.build/` is preserved.

```yaml
latest_principal_architect_ruling: VIP-RUL-396
accepted_engineering_anchor: 08926d9420a465501e031cac93c4fc697f983ea8
closed_packages: [CP00, CP01, CP02, CP03]
active_model_free_prototyping: [CP04]
active_read_only_investigation: [CP05]
pending_packages: [CP06, CP07, CP08]
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
production_model_owner: NOT_AUTHORIZED
```

The required next submission is the completed prototype decision packet, including experiment failures/inconclusive cases, interpreter identity, topology/lock evidence, native-blocking watchdog results, repetition distributions, protocol/acceptance proposal, executable implementation plan, expanded CP05 mapping, and exact commit/tree.

## VIP-RUL-397 — authority reconciliation and CP04 Guardian prototype

The Architect confirmed RUL-385 as historical succession authority but explicitly ruled that it did not reopen CP00; RUL-386 already closed CP00, and RUL-396 remained binding for current CP04. RUL-397 rejects the standalone worker-side Python EOF watchdog as sole orphan protection after the two generated native-block results (1.9932 s and 2.0016 s), preserves the worker-held resource lock, and authorizes an independent Guardian prototype as revised candidate. CP04 production remains pending. G01–G10 must pass before continuing the remaining P01–P18 waves. No persistent service/launchd, privileged setup, EG2/MPS, protected archive, package download, Owner activation, or canonical-main change is authorized.

Durable fixtures, raw JSON/tracebacks and SHA-256 manifest: [RUL-396 Wave A prototype evidence](prototypes/rul396-wave-a/README.md). Qualified interpreter is `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` (Python 3.13.18 arm64). Candidate B native watchdog failure is accepted as an architectural limitation, not a harness failure. The improved Guardian-as-worker-parent prototype produced 20/20 controller-death/resource-lock handoff iterations with no recorded failures (median 70.94 ms, maximum 71.72 ms), plus P10-A pre-lock death, native startup/inference-like termination, Python-scheduling blocking, and orderly P18. Two separate Guardian-loss smoke cases (cooperative and native-inference) passed the live-controller process-group fallback; this is not repetition qualification. Wave B admission race/identity/stale socket/release tests passed 20/20. Wave C generated single-process scheduler semantics P03–P08 passed after correcting the recorded test-driver and fairness failures. P03–P08 are not independent multi-process client integration evidence.

Open before topology selection: mandatory Guardian lifecycle G01–G10, worker crash P09, generated RSS P14, emergency stop P15, protocol adversarial P17, remaining P01–P18 coverage including queued/active shutdown, integrated repetition E, and process identity/combined-failure boundary. No topology is selected for production. CP05 read-only investigation continues; no folder access/indexing.

```yaml
latest_principal_architect_ruling: VIP-RUL-397
historical_succession_authority: VIP-RUL-385
closed_packages: [CP00, CP01, CP02, CP03]
active_model_free_prototyping: [CP04]
active_read_only_investigation: [CP05]
cp04_candidate_b_standalone_watchdog: REJECTED
cp04_independent_guardian: PROTOTYPE_CANDIDATE / G01_G10_PENDING
cp04_production_implementation: NOT_AUTHORIZED
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
canonical_main_modification: NOT_AUTHORIZED
```

## VIP-RUL-397 / Guardian A3 evidence checkpoint

RUL-397 was read in the active Architect conversation. It confirms RUL-385 as historical succession authority, keeps CP00 closed, retains RUL-396, rejects Candidate B's standalone worker Python EOF watchdog, and authorizes independent Guardian qualification. The full ruling requires G01–G10 before remaining P01–P18 waves, requires preservation before more experiments, and keeps CP04 production implementation pending.

A3 smoke G01–G10 completed with generated Python/native fixtures using Python 3.13.18 arm64. Corrected assertions passed in the final smoke run. Repeated selected paths passed 20/20 each: G03 Guardian loss during native inference-like blocking (median 9.976 ms, max 14.897 ms), G05b Controller loss after worker lock acquisition but before construction (median 3.214 ms, max 3.241 ms), and G09 replacement/cleanup lock handoff (median 86.187 ms, max 91.149 ms). Full per-iteration output, harness sources, fixture source, initial failures, inconclusive runs and hashes are preserved at [RUL-397 Guardian A3 evidence](prototypes/rul397-guardian-a3/README.md).

G06 records the remaining combined-failure limitation: simultaneous Controller and Guardian death left the generated worker alive; its lock remained held and replacement was denied until the temporary harness cleaned it. Thus the Guardian candidate is promising for single-supervisor loss but does not prevent every orphan. G07 checks generated PID/token refusal only; production macOS process identity remains unresolved. G08 is a narrow stop/EOF idempotence smoke. G01–G10 do not establish real Desktop/MCP multi-process integration, real EG2/MPS behavior, production process identity, or a reliability rate.

Current execution: A3 closed for this generated scope; continue the already authorized CP04 prototype with remaining Wave B–E cases (notably P09, P14, P15, P17 and integrated repetitions), then return the complete consolidated decision packet. CP04 production remains pending; CP05 remains read-only. CP00 stays closed. No Owner action is required. No real model/MPS, service, launchd, privileged setup, download, archive access, folder indexing, Owner activation or canonical-main mutation occurred.

```yaml
latest_principal_architect_ruling: VIP-RUL-397
closed_packages: [CP00, CP01, CP02, CP03]
active_model_free_prototyping: [CP04]
active_read_only_investigation: [CP05]
cp04_wave_a3: G01_G10_SMOKE_PASS; G03_G05B_G09_REPEATED_20_OF_20
cp04_combined_controller_guardian_failure: ORPHAN_WORKER_RETAINS_LOCK; REPLACEMENT_DENIED
cp04_independent_guardian: PROTOTYPE_CANDIDATE; PRODUCTION_TOPOLOGY_UNSELECTED
cp04_production_implementation: NOT_AUTHORIZED
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
canonical_main_modification: NOT_AUTHORIZED
```

## VIP-RUL-398 — A3 acceptance, G06 recovery and B–E continuation

RUL-398 independently verified campaign HEAD `6f15a8234abbd34862f59165842b6181213bbd77`, remote identity, ancestry and A3 evidence preservation; canonical main is unchanged. It accepts G01–G10 smoke within documented scope and the G03, G05b and G09 20/20 repetitions, while retaining all harness failures/inconclusive evidence. It emphasizes that G06 combined Controller+Guardian death leaves a locked orphan: exclusion is safe, ordinary-use availability/recovery is not. Production macOS process identity and broad concurrent termination are unresolved; real EG2/MPS teardown is NOT_OBSERVED.

Binding permanent requirements: CP04-R01 `COMBINED_SUPERVISOR_FAILURE_RECOVERY`, and CP04-R02 `PLATFORM_PROCESS_IDENTITY_AND_SIGNAL_AUTHORITY`. RUL-398 authorizes G06-R1–R7 and remaining Waves B–E. Safe recovery must verify both prior supervisors are inactive, worker ownership and identity with a supported platform mechanism, exclusive recovery ownership, unrelated-process safety, and old worker exit before replacement. Fail closed if identity is uncertain. No manual Owner PID handling; no kill based only on PID file, command-line substring, token or stale socket. Compare direct-child wait/reap, process creation identity/check-to-signal race, process groups and OS supervision; no persistent LaunchAgent installation. Continue B–E independently: compatible/incompatible release identities and global lock, sustained fairness, reliability/protocol/admission cases, and integrated stress. CP05 read-only mapping may continue. CP04 topology and production implementation remain pending.

```yaml
latest_principal_architect_ruling: VIP-RUL-398
closed_packages: [CP00, CP01, CP02, CP03]
active_model_free_prototyping: [CP04]
active_read_only_investigation: [CP05]
cp04_a3: ACCEPTED_WITH_LIMITS
cp04_r01: COMBINED_SUPERVISOR_FAILURE_RECOVERY / ACTIVE
cp04_r02: PLATFORM_PROCESS_IDENTITY_AND_SIGNAL_AUTHORITY / ACTIVE
cp04_g06_recovery: G06_R1_R7_AUTHORIZED
cp04_waves_b_e: AUTHORIZED
cp04_production_topology: PENDING
cp04_production_implementation: NOT_AUTHORIZED
real_model_execution: NOT_AUTHORIZED
package_downloads: NOT_AUTHORIZED
owner_runtime_activation: NOT_AUTHORIZED
canonical_main_modification: NOT_AUTHORIZED
```

## VIP-RUL-398 continuation — G06 recovery and Wave B/C/D evidence

RUL-398 supersedes earlier CP04 prototype status: G06-R1–R7 and Waves B–E are authorized; CP04 production topology remains pending. G06-R evidence is preserved in [recovery packet](prototypes/rul398-g06-recovery/README.md). Generated checks characterize orphan detection, exclusive recovery locking, stale unrelated identity refusal, native-blocked worker termination, denied replacement when termination is unconfirmed, exactly-one contender after recovery, and recovery-process death. The prototype's check-to-signal race is unresolved and explicitly disqualifies the fixture as a production process-identity mechanism.

Generated Wave B/C/D observations and source are in [RUL-398 Wave B/C/D](prototypes/rul398-wave-bcd/README.md). These include one global lock across two release runtime directories, a direct-child crash/reap lock-release path, a sustained fairness trace, and a separate asynchronous framing/lifecycle probe. P14 is only a process-local allocation sample; P15 phases are minimal generated child stop fixtures. P17 coverage remains bounded. No production runtime or integrated Desktop/MCP execution is established. Wave E and full P01–P18 / G01–G10 consolidation remain open.

RUL-398 Wave E has an initial integrated generated trace: two compatible clients received queued acknowledgements before owner loss; both transport streams then terminated, no request replay was observed, a worker-held global lock denied replacement, and release mismatch was rejected. This is not sufficient for integrated acceptance: see [Wave E evidence](prototypes/rul398-wave-e/README.md). Broad G08 concurrency and repeated integrated stress remain open.

Wave E was extended with 20 generated concurrent G08 stop-request races. All 20 direct-child workers reached a terminal state and released their lock; this is a narrow signal-race fixture, not two complete supervisors or production identity. See the detailed per-iteration rows in [Wave E evidence](prototypes/rul398-wave-e/README.md).

## VIP-RUL-399 continuation

RUL-399 corrects Wave D/E evidence classification and requires a single coherent Controller–Guardian–worker–client prototype, safe ownership/termination analysis, independent RSS enforcement, and actual generated emergency-stop injection before topology disposition. CP05 source-only mapping is recorded in `CP04_DETAILED_ARCHITECTURE.md`. A new generated component probe closes only P14/P15 gaps: independent `ps` RSS sampling detected a 32 MiB generated threshold, terminated a direct child, and confirmed exit; one-shot SIGTERM injections during construction/inference-like/idle phases confirmed direct-child exit. Raw inputs/results and SHA256 manifest: `prototypes/rul399-resource-stop/`. The observed RSS overshoot was 54,542,336 bytes above the threshold; not a hard ceiling. Integrated E01–E12 remains NOT_OBSERVED, and CP04-R01/R02 remain unresolved; no production topology is selected. A consolidated readiness blocker is being returned to the Architect rather than misrepresenting component results as integrated qualification.

## VIP-RUL-400 — convergence and CP05 design authority

RUL-400 deliberately accepts fail-closed availability after simultaneous Controller+Guardian death; it does not qualify G06 recovery and does not relax the prohibition on uncertain PID signaling. Persistent OS supervision and launchd are deferred. Conditional Controller–Guardian–worker topology is the leading candidate, subject to integrated E01–E12 and safe Controller action on Guardian loss. P14/P15 generated component evidence is accepted with limits. Final CP04 prototype is authorized. CP05 detailed architecture design is authorized in parallel; implementation remains pending. The native Codex CP05 fresh-thread attempt failed with `create_thread received invalid arguments`, so no delegate or shared-worktree writer was substituted. CP05 design was continued serially by the main controller.

## VIP-RUL-401 — CP05 design acceptance and planning

CP05 detailed architecture accepted with amendments CP05-F01–F05; executable implementation planning authorized, production implementation and real media remain prohibited. Amendments cover permission propagation, distinct library/occurrence/content/revision identities, mutation checks before and after processing, verified partial-coverage publication, dependency-aware reuse, durable job reconciliation and one shared CP04 model owner. MCP may not add arbitrary roots; existing-library job request/cancel remains conditional. Detailed plan: `docs/superpowers/plans/2026-12-19-vip-cp05-library-implementation-plan.md`; amended architecture: `CP05_DETAILED_ARCHITECTURE.md`. CP04 final E01–E12 integration continues. A native Codex design-thread attempt could not verify binding and no delegate was used.

## VIP-RUL-402 — CP05 clarification acceptance / CP04 priority

RUL-402 accepts all three CP05 review clarifications: verified partial coverage requires a current complete root inventory; unavailable root retains the previous generation without asserting current coverage; uncertain execution ownership is `INTERRUPTED_UNCERTAIN` and is not replayed; CP05-I is generated-only. No further CP05 architecture cycle. CP05 plan review is pending and no production implementation is authorized. CP04 E01–E12 integrated prototype is the active priority under RUL-400; no new scenario scope was added. Canonical main remains unchanged.

## VIP-RUL-411 — controlled pause checkpoint

Owner-directed development pause. No tests, review, implementation, or other qualification work is to resume until explicit Owner resumption. No process was running when the pause was recorded. Current E worktree: `/Users/yusuf/.codex/worktrees/vip-rul410-cp05-e-20261219`, detached at `96da43e38dce3115d05b1d59770e77d10e69269c`; staged tree `2fcde1905c8b69df2131da168cbedaa730d6d522`; working-tree tree including unstaged and untracked files before this ledger update `69c4c93e9baa61cbd4637041154f634e831b1c78`. Staged baseline is CP04/CP05 integration; unstaged edits affect `src/vip_fvs/personal_library_jobs.py`, `personal_model_client.py`, `personal_model_controller.py`, `personal_model_ipc.py`, and matching job/client/IPC tests. New untracked E files are `src/vip_fvs/personal_library_indexing.py` and `tests/vip_fvs/unit/test_personal_library_indexing.py`.

Recover the pre-ledger E source state from `/Users/yusuf/.codex/vip-rul411-pause-20261219` (unstaged diff and untracked file copies) on top of baseline checkpoint `/Users/yusuf/.codex/vip-rul410-preservation-20261219-26`. Pause snapshot hashes passed. CP04 integrated baseline tree `3f1a95399ab3dafb97b327dc3f0666b56239c439` is preserved at checkpoint `-23` and its corrected F/G receipt-only review passed. CP05 integrated baseline tree `2fcde1905c8b69df2131da168cbedaa730d6d522` is preserved at checkpoint `-26` and its exact baseline review passed.

Completed before pause: CP00–CP03 remain closed per prior ledger; CP04-E capability-bound cancellation review provisionally accepted; CP04-F/G matrix narrowed after review and receipt-only follow-up PASS, with CP04-R06 still open; CP05-E0/F0 provisional evidence recorded; CP05-E generated-only implementation began under RUL-410. E TDD red was observed for the new video IPC operation and declared job units. The last full focused integrated run before the declared-unit accessor change was 155 passed in 13.77s; the last targeted post-change run was 13 passed. No CP05-E independent review has started. Pending: resume CP05-E, finish targeted/integrated verification, exact preservation and independent review; then conditionally proceed CP05-F through CP05-I. Signing/publication remains blocked; actual models, media, installation, activation, canonical-main changes and promotion remain unauthorized.

## VIP-RUL-412–414 | Single-agent resumption

Owner lifted 411. Verified pause overlay and baseline, reconstructed ab819bbcdd7538a272cbec0d102a74c6e856d2bf. Same detached CP05-E worktree and staged baseline. PA 413/414 allow generated work only. CP05-E dedicated CP04 client and seal completion, F generated single-revision publication and reopening. Focused model/library plus client routes and local search transport passed 165 tests in 14.58s. Self-review found changed evidence during inventory scan, reproduced and added final artifact verification. No independent acceptance. CP05-R01 cross-restart execution reconciliation and CP04-R06 remain open. Uncertain jobs block replacement and publication. Partial coverage tested with unsupported format only. Search, broader failure coverage, G packaging/bridge, H and I remain pending. Signing and remote publication held.

Recover from /Users/yusuf/.codex/vip-rul412-checkpoint-20261219-03. Check SHA256SUMS and STATE.json. In a separate empty checkout at recorded base apply baseline.diff with git apply --index then overlay.diff with git apply without staging. Compare full tree using a temporary index. Preserve all earlier worktrees and checkpoints.

## VIP-RUL-415/416 | Generated CP05-I

F checkpoint 04 tree 2026f08cf39ba6ebaa1c59cac3d60ad82f8d323b and G/H 05 tree 79829778ad7b289e937d07a7369d45f60ae8d7c0 provisionally accepted for continued engineering. Generated integration authorized. CP06 planning only. No operational installation or activation.

Checkpoint 06 uses tests/vip_fvs/integration/personal_library_fixture.py with explicit temporary generated roots. Desktop selects by native NSOpenPanel. Independent MCP process receives an explicit startup ID scope and no folder arguments. Existing CP04 controller and one synthetic worker. Real bridge and MCP stdio test covers cancellation at a terminal result, retry, sealer, publication, search, denied second library, source bytes and MCP reopening after bridge exit. Single synthetic worker PID log, no proof of real constructor count or simultaneous cold start. No production decoding. No cross-restart reconciliation. No arbitrary roots or RC01 data. First test attempt exceeded socket pathname length, then SDK error property corrected.

GUI observation on /private/tmp/vip-generated-8db29223, org.centaurioun.vip.fixture8db29223, temporary debug bundle. Selected Clips, observed 0/2 running, cancelling then cancelled, retry, 1/2 then 2/2, 2 included and 1 explicit unsupported exclusion. First GUI search failed despite successful wire response. Reproduced decimal conversion failure and dot product above one. Corrected normalized cosine and dedicated typed Swift decoding. Relaunched rebuilt app, refreshed saved library without reindex, queried fixture. GUI and concurrently open independent MCP agreed on occ_d2a57f6c and occ_09328476 prefixes, PTS [0,2) at 1/30. MCP digest b4ea5c2878ca6269fa03b724c5bff15dd5d07b48fa9b1e0048f10fedd88ef20f matched pointer. Both GUI builds and generated owner exited cleanly. Initial unbundled development process had no visible window and was interrupted. No installed-app or archive claim.

Focused Python 188 passed in 17.65s (personal model/library unit sets, bridge wire fixtures, MCP tools, personal model routes, local search transport and generated library integration). Swift 159 passed in 3.800s (PersonalLibraryManagementTests, BridgeEnvelopeTests, LibraryPageStateTests). Self-review only. Pending incremental reuse/resume and broader fault cases, real packaging, shipped permissions, CP04-F01/F03, CP04-R06 and CP05-R01. Independent review pending.

## VIP-RUL-417–419

See CP06_TRANSITION.md for the single transition packet and D01–D12. Checkpoint /Users/yusuf/.codex/vip-rul412-checkpoint-20261219-12 preserves the checkpoint 11 tested implementation plus evidence. Use the -03 recovery procedure with the new directory. RUL419 conditionally authorizes single-agent CP07 audit and bounded remediation after D and preservation. CP08 held. Never infer permission for signing, publication or operational activity.

## RUL420–421 | CP07 self-audit
See CP07_AUDIT.md. Tree 15 tested. Checkpoint 16 adds audit records. Apply the checkpoint 03 recovery procedure to 16. R01/R06 operational acceptance, independent review and CP08 release pending.

## RUL422 | CP07 provisionally closed, CP08 submitted

Current matrix in CP08_QUALIFICATION.md. Checkpoint 17 adds only this evidence and ledger to 16. Preserve the original staged split. No signing or publication.
