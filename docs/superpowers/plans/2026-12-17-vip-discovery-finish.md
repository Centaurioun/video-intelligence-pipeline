# VIP Discovery Finish Implementation Plan

> **For agentic workers:** Use the repository Execution Portfolio and Superpowers dispatching-parallel-agents. Follow the H3/H4 override in [AGENTS.md](../../../AGENTS.md) instead of serial review of every inner step. Planning record only.

**Goal** — Yusuf can find, inspect, reopen and save a relevant moment, then retrieve it independently via MCP, on a documented local workload.
**Architecture** — One existing Python core and admitted generation, SwiftUI/Bridge and independently started MCP. Keep ranking, media rights, preview and presentation distinct.
**Tech stack** — Existing Python environments, Swift/macOS, local EG2 candidate and current storage. No dependency additions in this plan.
**Spec** — [Decision, evidence and six passes](../specs/2026-12-17-vip-discovery-finish-design.md). [31 H3 packets with procedures and tests](2026-12-17-vip-discovery-packets.md). Follow the [native runbook](../../architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md) and [v5 resource policy](../../portfolio/portfolio-v1/resource-policy-v5.yaml).

## 1. What to finish

VIP-FIN-26 is a delivery view. Preserve existing Atlas, R279, P6 and D6 evidence, IDs, weights and handoffs. Do not add this count to the old denominator. H0 owns the result. H1 owns a milestone. H2 owns a coherent capability. H3 is the executable or decision packet. H4 is optional isolated help within a packet. No roots for heading labels. No new implementation unless a specific existing outcome fails.

| H1 and accountable lead | H2 and H3 | Milestone exit |
|---|---|---|
| A Library · core lead | A1 input A11/A12, A2 ingest A21/A22 | A real eligible generation can be built once, independently admitted and reopened. |
| B Search · retrieval lead | B1 runtime B11/B12, B2 intent and hits B21–23 | Attributed, repeatable hits and honest empty state on admitted data. |
| C Utility · study lead | C1 admission and protocol C11/C12, C2 trial C21–24 | A reproducible decision including negative or inconclusive results. Positive evidence required to claim demonstrated utility. |
| D Desktop · native lead | D1 browsing D11–13, D2 workflow D21–24 | First user can inspect, play, save and reopen the same moment. |
| E MCP · client lead | E1 tools and parity E11/E12, E2 client E21 | Independent client journey and local fallback demonstrated. |
| F Delivery · integration lead | F1 bounded qualification F11/F12, F2 recovery, size and release F21–24 | One attributable release candidate and explicit supported scope. |

### Definition of done by delivery, not packet count

- [ ] **Generated demonstration**: F23 combined candidate, actions and failure states exercised through test seams. Distinguish actual UI observation from injected state.
- [ ] **First usable slice**: D24 + E21 on compatible versions, no missing core action. Record setup steps, source identity parity and observed latency.
- [ ] **Utility decision**: C24 on preregistered data. A negative decision closes the experiment but leaves the useful-search objective open.
- [ ] **Discovery v1**: F24. All launch-critical claims bound to accepted evidence. Label the supported size. A 5–10 video study cannot establish archive-wide reliability.
- [ ] **Archive target**: only when a separately admitted expanded scope has measured eligible vs indexed hours, coverage failures and recovery. Until then leave this row open, even after a limited release.

Report each checkpoint as demonstrated / partial / blocked / unobserved with date and evidence. Count verified packets separately from outcomes. Do not translate lines of code, RUL numbers, overlapping tests, preparatory work or a completed trial into percent done.

## 2. Dependency map

Arrows show prerequisites. Commas join required predecessors. The register supplies exact S/B/V edge strength. Human and external gates may run concurrently with engineering. No vertical barrier.

```text
Library      A11 ┬─> A12 ─┬─ (+ B21) ──> B22
                 ├─> A21  └─ (+ A21, B12, C11) ──> A22
                 └─> F21
Runtime      B11 ──> B12        A22 + B22 ──> B23
Study        B22 ──> C21        C12 + C21 + B23 ──> C22 ──> C23 ──> C24
Desktop      D11 + D12 + D13 + B22 ──> D21 ── (+ A21) ──> D22
Native       F11 ──> F12 ── (+ D22) ──> D23 ── (+ B23) ──> D24
Client       E11 + B22 ──> E12 ── (+ B23) ──> E21
Size         F21 + B23 ──> F22
Assembly     D22 + E12 + C21 + F21 ──> F23
Decision     F23 + D24 + E21 + C24 + F22 ──> F24
```

**Dependency audit.** 6 H1, 12 H2, 31 H3, 44 directed edges. The earliest topological layers below show possible overlap with releases and inputs available. A packet starts as soon as its own row allows. Never wait for an entire layer.

```text
1   A11  B11  B21  C11  C12  D11  D12  D13  E11  F11
2   A12  A21  B12  F12  F21
3   A22  B22
4   B23  C21  D21  E12
5   C22  D22  E21  F22
6   C23  D23  F23
7   C24  D24
8   F24
```

**First dispatch on activation.** H0 rechecks live refs and selects the approved engineering descendant with the cited code. Pin SHA/tree, active leases and one integration owner. Qualification stays on its separate verified local lineage. Sibling branches start from the applicable base, never from a stale remote-tracking guess.

| Frontier | What starts as soon as ready | What it unblocks |
|---|---|---|
| Initial independent set | A11, B11, B21, D11, D12, D13, E11. C11 and C12 prepare in parallel with the custodian and study owner. F11 only within existing scope when the native route needs it. | Generated input/output contracts, user-facing checks and explicit missing external inputs. No waiting for the sandbox. |
| As inputs arrive | A12, A21 and F21 after A11. B22 consumes A12 and B21. Independent B12 only with runtime release. | Reopen proof, native action contracts, cost and source continuity. |
| Fan out | B22 feeds C21, E12 and D21 as each sibling input lands. D22 follows D21 and A21. F23 converges verified changes. | Generated first workflow. Component verification can overlap unrelated implementation. |
| Live streams | A22 then B23. C22–24, E21, F22 and D24 progress when their own prerequisites land. D23 can proceed before the trial. | Human evaluation, supported-client, scale and desktop evidence. Serialize conflicting resource use only. |
| Converge | F24 after all incoming edges, recheck actual release tree. | Explicit user acceptance, limited release with documented exceptions or hold. |

**Decision joins.** C12 has an independent preparation exit. C22 verifies the signed-off private protocol against C11 and the actual B12 profile before revealing rankings. Do not change queries or thresholds after exposure. Pin the B23 non-scored direct query for D24 and E21, compare exact semantic identities at F24, independent of client-local opaque IDs. If either route changes its source or index, recheck affected evidence. Before integration or real operations require verified transitive closure of consumed S/B/V inputs on a compatible assembled tree. S and B only accelerate reversible development. F23 covers the model-free product subset, excluding unneeded experimental code. A later change invalidates affected receipts even when F23 previously passed.

**Bottleneck rule.** There is no measured calendar critical path. Track earliest unblock by max(predecessor completion, permission, lease availability) plus observed duration. Prioritize A11→A12→B22, B11→B12 and C11 because they feed A22/B23, alongside D21→D22 and the native-only F11→F12. Record blocked age and next action per packet. Recompute the longest remaining chain from measured durations. No invented finish date.

| If delayed | Affected work | Keep moving |
|---|---|---|
| No eligible videos or D3 boundary | A22 and its live descendants | Generated parity, scoring, operator setup, recovery, eligibility decisions. |
| Native containment or launch issue | D23/D24 | Headless trial, MCP, reliability on independently eligible route. Never infer D3 from F12. |
| Judges unavailable | C23/C24 | D24, E21, F22 and F23. No AI gold substitution. |
| Tool cannot bind isolated thread | Affected H3 writer | Freeze exact blocker, retain work, run independent available lanes, use authorized independent source review. No repeated guessed schemas or shared checkout. |
| Main or source drift | Affected consumed paths | Compare blob and contract fingerprints, mark stale descendants, revalidate only impacted proof. |
| Pilot is weak | Utility claim and final acceptance | Classify miss vs coverage vs label uncertainty. Change one justified cause, preserve baseline, use held-out evidence. No automatic new model or open-ended benchmark. |

## 3. Operation and data boundaries

Release codes in the register identify requirements, never permissions. **S** ordinary generated/model-free engineering subject to active lease. **P** private preparation and decisions, templates may start without data. **Q** qualification source work within its own ruling. **M** exact runtime/model release. **N** separate native or qualification release per operation. **R** explicit input, operation, resource, retention and disclosure scope. **J** named human access and authorized analysis. **L** acceptance and release decision. Execute no private operation from a status label. Real build, output admission, read-only retrieval, optional external assistance and playback each require applicable scope. No automatic operational retry.

Use the Owner's existing Mac as proposed first target. The Owner and study lead agree target size, acceptable operating costs, judge availability and acceptance session before the corresponding run. Record actual OS, hardware, runtime, selected supported client (Codex first), workload limits, disk/memory/time ceiling, stop condition and user availability before that action. Unset is pending, never unlimited. No cloud handoff by default. F11 accepts existing equivalent evidence if a different approved route obviates the fixture. Preserve the old branch and explicitly record why the experiment was bypassed. Check descendant state separately from direct-child reap. No requirement to finish a generalized sandbox product.

**Shared contract owner** A12 pins generation/profile and occurrence/revision identity with A11. B22 owns query and result semantics. A result carries query/config identity, generation, source occurrence, revision, stream, integer start/end PTS with rational timebase, rank, uncertainty and availability. Use opaque references across public boundaries. Preserve score provenance. No nominal FPS conversion. Compare only like-for-like queries on the same snapshot. Keep existing assertion classes. Missing evidence stays NOT_OBSERVED.

**Study rules** from [RUL-138 Track C](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f0f2238a063a93f9da214907b0abcf28aef00896/docs/agent-runs/2026-12-16-rul138-track-c-rul130b-preparation.md). C12 study owner freezes all settings and minimum evaluability before scoring. Use the same admitted sources and queries. Semantic vs metadata MATCHES_ONLY primary, forced Top-K separate sensitivity. Primary video success is at least one USEFUL in top 5 per query. K=10 secondary. Rate exact moments separately with fixed context. No paired moment lift from a video-only baseline. Localization requires independent interval gold. Preserve completed empty, explicit abstention, failed/missing pairs, CANNOT_JUDGE and all denominators. Report no-match false positives separately. Three ordinal classes, exact and linear weighted kappa primary agreement, quadratic sensitivity. Proposed +10 percentage points video success and ≤5 points increase in no-match false positives remain provisional. Show absolute counts and uncertainty, flag coarse small-sample resolution. With only five videos Top-5 may exhaust the gallery. Preregister Top-1 and Top-3 as secondary diagnostics and show gallery size and returned counts. If the endpoint cannot discriminate, record inconclusive, never switch the primary post hoc. A negative or inconclusive C24 holds full discovery acceptance. A separately accepted limited demo must disclose that limitation. A single profile trial cannot select the best window length or prove full recall. Keep mappings, seeds, media, embeddings and private labels outside Git.

## 4. Controller playbook

1. Read [controller entry](../../../.orchestration/remaining-work/CONTROLLER_START_HERE.md), applicable baseline instructions and current ledgers. Reconcile existing acceptance before allocating work. Freeze a row only when its owner, exact paths, test data, consumed artifacts and exit checks are known. No claim that a root is currently running.
2. Inspect live native tool schema. Create fresh top-level Codex threads for independent eligible H3 engineering packets and start eligible turns before waiting. Requested Luna medium per v5, record actual availability. Verify project, isolated worktree, branch, HEAD/tree, clean scope, current grants and exclusive lease read-only first. Serialize Worktree Admin. No fork or in-process agent as substitute for an H3 root. Human decisions stay with humans. Record IDs, overlap, unused capacity and reason.
3. Inside one H3, H4 work can split fixture design, disjoint test families and read-only tracing. One writer per path, branch, database, generation or shared environment. D21 owns bridge.py, E11 owns mcp_tools.py and mcp_server.py, D22 owns VIPDesktopApp.swift. Queue shared type changes under a single owner before consumers. C21 owns scorer changes. F23 alone assembles. H4 readers never integrate.
4. Lightweight work is adaptive. v5 starts heavy CPU and FFmpeg at two leases each, calibrates toward three or backs down to one. Model/MPS requires its own release and measured capacity. Use one writer for the pilot generation and serialize its competing model runs for comparability. Calibrate mixed loads separately. One environment admin. No artificial four-worker cap or duplicate work to fill slots.
5. BUILD → independent VERIFY → integrate or bounded REPAIR. Keep unrelated work moving. Before merging, require review of exact candidate and relevant verification. If already satisfied, attach equivalent evidence and stop. For defects use systematic debugging then TDD on a focused fixture. Preserve a real red, smallest fix, green, relevant regressions and review. Distinguish compilation/environment errors. Cap same-cause failed generations per v5 (default three), park affected descendants and state a concrete reopen condition.
6. Maintain one durable row per packet in the existing Goal ledger. Rehydrate after interruptions. Before publication follow repository checks. Do not force push, prune, clean or merge old branches wholesale. Product integration needs separate authority. Record canonical main and execution refs separately.

### Copyable H3 dispatch and receipt

```text
VIP-FIN-26 / <H3> / <generation> / <controller and owner>
Read the exact register row, design and cited baseline.
Project, branch, worktree, base SHA/tree, exclusive paths, lease expiry:
Consumed predecessor receipts and fingerprints, active release, allowed inputs, caps:
First reproduce the stated user step. Reuse or prove one gap. No adjacent expansion.
Pass condition, focused selector, negative case, abort rule:
Return candidate SHA/tree and parent, changed paths and consumed contracts,
observed commands/exits/counts/skips, user outcome and evidence locations,
review disposition, local vs remote durability, released resources,
blocker owner, next runnable IDs and restart instruction.
```

### Verification procedure for each engineering packet

- [ ] Bind concrete scope above. Confirm the row's exact module and test location on the assigned base before writing. Inspect test selection for effects. Use generated fixtures only in S. No historical test roots.
- [ ] Reuse equivalent evidence or run the smallest applicable test. Example from the engineering checkout with approved existing interpreter: `PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_retrieval_study_run.py`. Swift example: `swift test --package-path apps/macos/VIPDesktop --scratch-path "$FRESH_APPROVED_SCRATCH" --filter LibraryPageStateTests`. Require an explicitly bound, fresh scratch path. These examples never release physical fixtures or launchers.
- [ ] For a gap, pin one failing negative or happy-path assertion from the row, correct only its owner surface and rerun. Verify the listed suites and dependent seam. Zero unexpected failures, explain skips and preserve limitations.
- [ ] Submit one immutable feature packet for asynchronous independent review. Validate receipt against exact current inputs. On convergence check compatible candidate ancestry and affected parity, preserve rejected attempts and mark any stale evidence. Report the first unmet user step rather than a generic green summary.
