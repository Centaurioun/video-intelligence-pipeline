# VIP-EX-144–146 — Operational recovery checkpoint

**Date:** 2026-12-14 (Europe/Istanbul)
**Governance branch/base:** `docs/vip-ex-099-c05-progress-20261214` at `f485b14e05a7f779519e0d497aa895698eced6f5`
**Status:** prospective control-plane checkpoint; canonical `main` unchanged.

## Accepted state and authority

- EX-143 is `ACCEPTED_WITH_LIMITATIONS`; the accepted integrated candidate remains `684ae454e1c036730cb6dd863f03672edad2738c` / tree `31751929dc54881dfc1cf85172c0a389f2148114`.
- Engineering closure remains 22/22; portfolio closure remains 22/27. C03 physical allocation remains 14/14 closed.
- EX-144 parked F03 historical recovery as `NOT_OBSERVED` and historical reservation consumption as `UNKNOWN`. It created one prospective, separate allocation: `VIP-F03-G2-A-001`, governed by `RULE-CONFLICT-VIP-F03-001`. This supersedes the prior procedural prohibition only for this exact generation; no old attempt is retrospectively classified or refunded.
- The one-test allocation allows at most two MCP server starts, two generated synthetic videos, 120 seconds total, 256 MiB test scratch and zero retries. It permits no product/test source modifications, models, protected media or provider activity. The test must use the ordinary product stdio process path and the exact frozen node in the Goal record.
- EX-145 accepted the reported incident containment without establishing historical sensitive-data exposure or external transmission. EX-146 accepted the stopped access path and no further private-session access as sufficient containment. Do not reopen or summarize unrelated session content. The F03 allocation remains unconsumed while runtime preflight is pending.

## F03 preflight checkpoint

- A dedicated detached source worktree is clean at the exact accepted candidate/tree. A different pre-existing E03 worktree contains untracked `apps/macos/VIPDesktop/.build/`; it remains untouched.
- The exact historical interpreter path named in EX-145 is CPython 3.13.18 arm64 with pytest 8.3.3 and MCP 2.3.0, but six packages differ from `requirements/vip04-mcp.lock` and pip is absent. It is not admitted for the attempt and must not be mutated.
- The dedicated environment at `/tmp/vip-f03-g2-a-001/runtime` uses installed CPython 3.13.18 arm64. Offline, hash-required recovery installed 32 exact packages from the MCP and Gate-0 locks, followed by task-required NumPy 2.5.5 and Pillow 13.0.0 under EX-147 and EX-148 from tracked EG2 lock blob `4eb493e596f95785e533f6d918ff0b0d4595f299`. Hash constraint enforcement is reported PASS; the exact selected wheel digests remain `NOT_OBSERVED`. No reinstall or cache search is authorized to obtain those individual digests.
- `uv pip check` reports all 34 packages compatible. pytest 8.3.3, MCP 2.3.0, model-free package/client imports and candidate-only `vip_fvs` imports passed as reported. The exact detached source worktree remains clean at the accepted commit/tree. FFmpeg and FFprobe both resolve to the Homebrew 9.0.2 keg; binary hashes are in the F03 Problem record.
- F03 still requires durable preregistration, sanitized process environment, a fresh empty owner-only scratch root, explicit wall-clock and aggregate-scratch enforcement, and exclusive process/attempt custody before its one test. No test, fixture or MCP process has started; no retry is allocated.

## Independent workstreams

- **D03:** Parallels 26.4.0 (57513) is installed; `prlctl list -a` reports no guests. The host is Apple Silicon arm64 with 24 GiB RAM and 54 GiB free at observation. This does not prove storage insufficiency: Apple's documented 128 GB VM disk is logical capacity, not established immediate physical allocation. Safe native host containment and guest provisioning feasibility remain `NOT_ESTABLISHED`. AXUIElement PID-targeted attachment is attachment only, not filesystem containment. D03 remains operationally held. Reuse R185/R186; do not rerun probes. A supported provisioning specification must bound actual storage, permitted file roots, sharing/network isolation, exact candidate/runtime, synthetic fixture, PID/process identity, positive/negative controls, permissions/resources, retirement/abort and evidence collection. No VM/app/fixture launch, OS download/install or host permission change is authorized.
- **G03:** R166 remains `PROTOCOL_PREPARED_ONLY`; R227 records no evidenced exact permission-cleared source set. The 130 content digests are metadata only and establish neither rights nor lineage/grouping. Stage 1 exploratory evaluation awaits an exact cleared corpus. Stage 2 confirmatory evaluation remains distinct and requires the frozen queries/pool and qualified independent human review. Actual media/model execution remains held pending `OA-VIP-G03-CORPUS-001`: the Owner identifies a specific non-protected collection and supplies source-specific local processing, derivative-artifact, retention and reviewer-access clearance. No source media was accessed.
- No new workers, product/test source writes, canonical-main changes or Gate promotion are released.

## Durable records

- Goal activation and exact attempt state: `.orchestration/goals/VIP-EX-143/activation.json`
- F03 allocation and preflight: `.orchestration/goals/VIP-EX-143/problems/VIP-PROB-F03-G2-001.json`
- Sanitized incident record: `.orchestration/goals/VIP-EX-143/problems/VIP-INC-EX144-ACCESS-SCOPE-001.json`
- EX-143 Goal activation and current F03 preregistration: `.orchestration/goals/VIP-EX-143/activation.json` and `.orchestration/goals/VIP-EX-143/problems/VIP-PROB-F03-G2-001.json`

## EX-147–148 admission reconciliation

The Architect accepted the runtime recovery with limitations. NumPy and Pillow additions are tied to the frozen EG2 lock; exact wheel digests stay `NOT_OBSERVED`, while installer hash enforcement is `PASS_REPORTED`. D03 storage feasibility is `NOT_ESTABLISHED`, not failed. G03 Stage 1 awaits the exact cleared corpus; confirmatory human-review requirements are not retroactively imposed on exploratory preparation. The exact prospective F03 test remains reserved and unconsumed until the complete preregistration/admission gate passes.


## Durable preregistration checkpoint

The Goal activation, sanitized incident record, F03 Problem preregistration, and this recovery checkpoint were committed as `bca0d6617cf23914130b5432a6c2c1c7c5fb34ba` on `docs/vip-ex-099-c05-progress-20261214` and verified at the matching remote branch tip before the prospective test. Canonical `main` remains `8b726fdb38835b808deddf6a654b22575abb3889`. This preregisters the exact test node and candidate, two server starts, two synthetic videos, 120-second deadline, 256 MiB aggregate scratch cap, zero retries, sanitized environment, and stopped/held workstreams. Attempt remains unconsumed until process start.

## VIP-F03-G2-A-001 result

Exactly one preregistered test invocation ran against the frozen candidate using the ordinary product MCP stdio route and the isolated sanitized environment. Result: **1 passed, 0 failed, 0 retries**. Pytest reported 1.80 seconds; the external supervisor measured 1.974 seconds wall time. Peak observed aggregate scratch was 87,140 bytes under the 268,435,456-byte cap. The test source uses two stdio sessions and generates two synthetic color videos with the fake embedder. Post-run process census found no matching F03 Python runner or `vip_fvs.mcp_server` process. Test log: `/tmp/vip-f03-g2-a-001/scratch/attempt.log`, SHA-256 `cea56812b2feed537d72f533dcd9bbebe462ea81cec364b5fd190dfe7346f2cf`.

This is a narrow synthetic stdio protocol qualification only. It does not resolve the historical F03-A/B-success/B-denial identities or reservation consumption, and no attempt is inferred unused. The one prospective allocation is consumed; no retry is authorized. D03 remains held and G03 remains held pending the exact Owner-cleared corpus. Integrated product candidate and canonical main remain unchanged.

## EX-149 follow-on preparation

EX-149 accepts VIP-F03-G2-A-001 as F03_G2_A_ACCEPTED / FROZEN, limited to actual-process MCP stdio transport and the demonstrated base discovery tools. It consumes its one-attempt allocation and permits no retry. Full F03 remains PARTIALLY_QUALIFIED; historical F03-A/B-success/B-denial identities and consumption remain unresolved. The Architect separately authorized G2-B harness preparation only, not execution. The prepared scratch-only harness and proposed bounded allocation are recorded in .orchestration/goals/VIP-EX-143/f03-g2-b-prep/PREPARATION.md; harness SHA-256 is eb75569411124faed75b329c57f2d1b3727d58a8341dca45922763165628f7f9. No test/runtime function or MCP process was started while preparing it.

### D03 focused Parallels feasibility assessment

Read-only observations: Parallels Desktop 26.4.0 (57513) is installed; prlctl list -a reports no registered guest. Host is Apple Silicon/macOS 27.0 with 24 GiB RAM and 54 GiB free at observation. Local installed-version prlctl create --help supports Apple Silicon restore-image mode and --no-hdd; prlctl set --help confirms device and sharing configuration categories. No VM was created or launched.

Official Parallels guidance describes Apple Silicon macOS guests using IPSW restore images, a default 64 GB virtual disk and only plain disk support; its configuration guidance states that plain macOS disks consume their full configured size. Therefore the default 64 GB plain disk alone exceeds the observed 54 GiB free host space by approximately 5.6 GiB, before IPSW, installed guest, app/runtime and reserved host headroom. This is a concrete feasibility blocker for the documented default local-storage route. A custom smaller plain disk is supported, but its minimum safe guest/application/runtime capacity has not been established. No already-available authorized external storage location is evidenced. Exact route remains held pending the smallest additional input: either an explicitly authorized storage location with enough free capacity for the full plain disk plus restore image, guest/application/runtime and host safety reserve; or an evidence-backed custom-disk size and installed guest/application storage estimate that fits the current host.

The containment design for any later separately released guest must disable host-home sharing (Parallels documents it enabled by default for macOS guests), avoid shared profiles/cloud/smart mounts/clipboard/drag-drop/USB, and disconnect guest networking before first boot. If files must cross the boundary, use only a named owner-only synthetic staging root, never a broad home share; classify guest-to-host transfer as a deliberate boundary. The test itself must run inside the guest, bind the exact app PID/bundle/signature/start identity with AXUIElementCreateApplication(pid), and include one exact positive target plus wrong-PID/absent-process negative control. Confirm existing Accessibility/Screen Recording permissions without prompting or changing them. Retire the app and VM cleanly, confirm process disappearance, and retain only sanitized evidence plus hashes. Candidate source remains 684ae454e1c036730cb6dd863f03672edad2738c; exact signed app artifact/runtime profile, fixture digest, reviewer/observer path and resource ceilings remain to be pinned in any future specific release. No install, download, VM/app/fixture launch, permission change or media was performed.

Primary Parallels references: [Apple Silicon macOS VM installation](https://kb.parallels.com/en/125561), [Apple Silicon macOS VM configuration and disk allocation](https://kb.parallels.com/eu/128842/), [network modes](https://kb.parallels.com/en/4948), and [isolate a VM from Mac](https://kb.parallels.com/en/112942). These official records supplement, and do not replace, installed-version or runtime verification.

G03 remains held. R166 is protocol-only and R227 records no exact cleared corpus. OA-VIP-G03-CORPUS-001 remains the next Owner action: identify a non-protected exact collection and evidence source-specific local processing, derivative-artifact, retention and reviewer-access rights. No media/model activity occurred.
