# VIP — Single-Video SigLIP2 Base Alpha: Ordered MUST, Deferred Commitments and Suggestions

**Anchor:** `main@1ee07c65215aa94e1ca0e236597fc6aaa00b662b` at initial inspection (2026-11-14); reverify on execution.  
**Parent Owner decision:** [13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md](13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md)  
**State:** `DESIGN_BACKLOG — NOT_EXECUTION_AUTHORITY`. Ordered alpha critical path; statuses are source-audit judgments, **not** a claim that tests were run in this documentation turn.

## A. Ordered alpha critical path (STOP when all acceptance criteria pass)

The following is a **dependency order**, not a mandate to create one PR or agent per item. Reuse any already-complete part; never implement duplicates. IDs remain stable when new dependencies are inserted.

| ID | Priority / acceptance | Current evidence | Minimum work remaining | Completion evidence |
|---|---|---|---|---|
| `A00` | P0 · authorize/align scope | **MUST_FOR_ALPHA — READY_FOR_READ_ONLY_RECONCILIATION** | Verify live code, preserve old V1 acceptance and frozen ADR-0002; produce a narrowly scoped **Owner decision packet for authentic Base model/media execution and any required contract exception**. Inventory unfinished work before creating new code. Do not conflate V1 completed engineering scope with incomplete V2 Gate B. | Fresh exact-main gap/authority matrix; Owner ruling for any blocked operations |
| `A01` | P0 · `AC-01`, local assets | **OWNER_BLOCKED_MUST for authentic operations** | Verify **whether** pinned SigLIP2 Base checkpoint/processor assets, license, digests and supported local Mac runtime exist; no implicit download, install or model open. Use established profile/semantic-space contracts, freeze effective identity. | Read-only asset/environment findings and separately authorized, verified authentic model identity |
| `A02` | P0 · `AC-01`, model semantic correctness | **PARTIAL: source-only SigLIP2 seam exists; native authentic runtime NOT_OBSERVED** | Implement only necessary authentic Base loader/session and tokenizer/processor/image-text/pooling correctness, dimensions (Base expected 768; verify), normalization, deterministic failure behavior and supported offline Mac runtime. Test against authoritative checkpoint semantics and paired image/text observations, **not** synthetic doubles alone. | Native session tests and real feature/semantic validity receipt on exact candidate SHA |
| `A03` | P0 · `AC-02`,`AC-06`, existing product integration | **PARTIAL: shared index/CLI and synthetic profile seams exist; authentic Base product path NOT_OBSERVED** | Bind the accepted Base runtime to existing `vip_fvs` and `persistent_local_index` entrypoints with minimum changed files, authorization before any media/model open, source immutability, source-native PTS, and model-space separation. Preserve historical SigLIP1 paths without building vector conversion. | Focused TDD + regression + refusal tests; observed native integration |
| `A04` | P0 · `AC-02`,`AC-03`,`AC-04`, useful indexing | **PARTIAL: persistent engine and query APIs exist; real Base end-to-end NOT_OBSERVED** | Under a separately scoped Owner grant, index **one** explicit real video with SigLIP2 Base; persist complete consistent generation; terminate the process; re-open generation in a new process and query without source re-decode/re-embedding. Reuse existing SQLite/index engine; no archive-scale rewrite. | Index integrity receipt + exact re-open/query trace with zero source-media re-index |
| `A05` | P0 · `AC-04`,`AC-05`,`AC-06`, honest result | **PARTIAL: V1 M3 returned top-5 POINT + measured PTS; V2 Base NOT_OBSERVED** | Return ranked source-attributable `POINT` results, correct PTS/timebase and compact report; verify a **small predeclared** set of genuinely visible positive moments in the same video, clearly distinguishing VISUALLY_OBSERVED from MATCHED. No benchmark/large reviewer panel. Reject bad model/index/source/output identities. | Known-moment mini-test, negative-path tests, report digest/PTS proof, limitations |
| `A06` | P0 · `AC-07`, Owner handoff | **NOT_OBSERVED for actual SigLIP2 Base alpha** | Give Owner one minimal offline/Mac CLI recipe covering prerequisites, first indexing, closing/reopening, independent query, where output is stored, known limits, exact commit/model/run IDs. Require independent final review and exact-SHA acceptance; do not create new UI/installer absent demonstrated necessity. | Owner-operable instructions + real receipt + CI/test results + explicit alpha verdict |

**Potentially already satisfied and therefore not new MUST work:** V1 preserved ref (`3586eeaa…`), profile-aware storage and query geometry (historical WBS `G1.2.1`/`G1.2.2` marked model-free complete), local indexer query and persistence APIs, core report format, source PTS/timebase discipline. Verify the consumed interfaces before attempting modifications.

**V2 current blocker reference:** `experiments/persistent_local_index/siglip2_native.py` explicitly lacks a default authentic loader and refuses authentic handoff. WBS `G1.2.3`, `G1.2.4`, `G1.3.1/2` have authentic gaps. Gate B previously recorded `NO_GO_BLOCKED`. This table **does not** promote them or authorize restricted operations.

## B. Explicitly deferred *existing commitments* — `DEFERRED_COMMITTED`

These remain real historical commitments / product work, **not alpha exit criteria**, and are not silently cancelled:

| ID | Deferred committed work | Why alpha does not depend on it | Later trigger |
|---|---|---|---|
| `D01` | SigLIP2 **SO400M** authentic implementation/verification | Base-only one-video alpha suffices | Separate post-alpha Owner execution grant |
| `D02` | ADR-0002 **V1 Base vs SigLIP2 Base vs SO400M three-way benchmark** | Decides later preferred archive representation, not whether Base indexes one video | All three candidates available and benchmark authorized |
| `D03` | Gate-0 formal diagnostic experiment, metadata baseline, blinded human/editor relevance assessment | Formal measured retrieval lift is distinct from bounded known-moment alpha sanity | Gate-0 separate Owner intake and approved real experiment |
| `D04` | Gate-2 real scale/restart/failure/recovery performance studies, queue/caching/concurrency optimization | Fresh-process index reuse is essential; optimized crash-resume and throughput are not | Representative workload/failure evidence and Owner selection |
| `D05` | Multi-source and full-archive rollout / scalable inventory | Single-video alpha does not need archive-wide indexing | Model decision, actual archive rights and explicit authority |
| `D06` | Gate-3 source-native interval refinement to exact edit boundaries, human editorial decisions, sealed edit plans | Alpha returns attributable search POINTs, not edit-ready cuts | Separate editing product milestone + Gate authority |
| `D07` | Render/export and technical/editorial QC pipeline | User-facing alpha is **index/search** only | Separate editing/export authorization |
| `D08` | CodeScene legacy **17-file/23-finding maintainability debt** accepted only on PR #266 | Non-blocking quality debt is not a new alpha feature | Next relevant functional change or Gate transition; test-driven minimum repair if it truly blocks alpha |
| `D09` | Existing historical/draft PR and portfolio cleanup, optional observability studies | Not on one-video critical path | Separate post-alpha triage; no automatic merge/delete/promotion |

**Reminder:** `D02` is expressly **committed** in ADR-0002, not a rejected idea. Owner freezes its *execution until alpha handoff*, not its decision history. Preserve any genuine security/integrity blocker even when a maintainability finding is deferred.

## C. Suggestions requiring a future decision — `SUGGESTED_NOT_APPROVED`

| ID | Possible later improvement | State |
|---|---|---|
| `S01` | Optional dedicated GUI/desktop or browser alpha frontend instead of existing CLI | No Owner approval; no implementation |
| `S02` | New video-reference/image-reference search capability beyond current necessary text query | No Owner approval; no implementation |
| `S03` | Expanded remote/provider/cloud/hosted runtime, account integration or background service | No Owner approval; no implementation |
| `S04` | Additional model families, speculative model conversions or broad plugin framework beyond accepted ADR profiles | No Owner approval; no implementation |

New ideas belong here **only** after checking they were not already committed. A suggestion is **not** deferred approved work; it may be rejected permanently.

## D. New-discovery / execution-log template (copy one per finding)

```yaml
id: ALPHA-FINDING-0001
reported_at_utc: "YYYY-MM-DDTHH:MM:SSZ"
observed_main_sha: "<40 hex SHA>"
source_paths: []
observation: "What was actually observed? No guesses."
classification: "MUST_FOR_ALPHA | OWNER_BLOCKED_MUST | DEFERRED_COMMITTED | SUGGESTED_NOT_APPROVED | REJECTED_OUT_OF_SCOPE"
alpha_criterion_blocked: "AC-01..AC-07 or NOT_APPLICABLE"
necessary_causal_link: "Why can alpha not pass without this? NONE for deferred/suggested"
minimum_fix_or_suggestion: "Smallest sufficient action; no adjacent features"
authority_needed: "existing grant reference | OWNER_DECISION_REQUIRED | no execution"
dependencies: []
proposed_owner: "one exclusive writer or read-only reviewer"
acceptance_test_and_expected_result: "Exact check; NONE for unapproved suggestion"
evidence_class_or_state: "MEASURED | MATCHED | VISUALLY_OBSERVED | AUDIO_OBSERVED | EDITORIAL_INFERENCE | NOT_OBSERVED"
disposition: "PENDING | IMPLEMENTED_VERIFIED | BLOCKED | DEFERRED | SUGGESTED | REJECTED"
proof_sha_or_receipt: "NOT_OBSERVED"
```

Keep the ledger **append-only in meaning**: corrections add a dated amendment, not historical deletion. During implementation use a task-local ledger under an isolated feature branch/worktree; integrate a concise summary in the alpha closeout. Do not create a new feature from a suggestion automatically. A dependency can be dynamically marked MUST **only if** its causal link to `AC-*` is demonstrated.

## E. Teamwork working contract and stop rules

1. One controller owns this alpha finish line. Use multiple isolated agents **only for genuinely independent, dependency-safe subwork** and exclusive writers; no agent-count target, duplicate campaigns or perpetual research cycles.
2. The controller first verifies `main`, reads governing contracts, compares real code against `A00–A06`, identifies already-finished/partially-finished components, and records an exact limited scope; it does **not** restart SigLIP1 or clone the architecture.
3. Work `A00 → A01 → A02 → A03 → A04 → A05 → A06` by actual dependencies. Reorder independent verification where efficient, never let later unapproved work gate earlier alpha delivery.
4. For a demonstrably necessary unforeseen dependency, append a finding with `AC-*` proof and run minimum TDD. If authority is missing, stop the affected path with a decision packet instead of imagining consent. Finish other safe independent work.
5. Classify all optional findings into `DEFERRED_COMMITTED` (existing approval) or `SUGGESTED_NOT_APPROVED` (new idea) without implementation. New gate/status/architecture policy needs separate Owner decision.
6. Verify tests and actual outputs at the **exact immutable accepted candidate SHA**; no fabricated measured evidence or silent upgrade from synthetic to real. One controlled merge/release path, no destructive commands, no direct main push contrary to enforced GitHub rules.
7. Stop after `AC-01…07` succeed and present the alpha **to the Owner**. Do not start the beta backlog without a new explicit decision.

### Bounded end-state report

```text
CANONICAL_MAIN_SHA:
ACCEPTED_ALPHA_SHA: NOT_OBSERVED
ALPHA_STATUS: NOT_STARTED | BUILDING | OWNER_BLOCKED | ACCEPTED_WITH_LIMITATIONS | ACCEPTED
AC_01_TO_07_EVIDENCE:
REAL_SIGLIP2_BASE_RECEIPT:
FRESH_PROCESS_INDEX_REOPEN_PROOF:
KNOWN_MOMENT_RESULT_PROOF:
OWNER_OPERABILITY_PROOF:
MANDATORY_DISCOVERIES_AND_FIXES:
OWNER_BLOCKED_MUST:
DEFERRED_COMMITTED:
SUGGESTED_NOT_APPROVED:
NON_CLAIMS:
NEXT_OWNER_DECISION:
```

**Do not label alpha `ACCEPTED` while a MUST criterion lacks actual evidence or an authorization remains blocked.**
## F. Owner ratification for alternatives and suggestions (2026-11-14)

The Owner accepts the **inclusion, categorization and documentation** of all suggestions and alternative approaches in this ledger and the accompanying scope-freeze decision. This is an approval of planning recommendations, **not** an instruction to build S01–S04, and **not** automatic promotion of `SUGGESTED_NOT_APPROVED` to `DEFERRED_COMMITTED`. A suggestion remains unapproved **for feature implementation** unless the Owner later issues a distinct post-alpha feature decision. The Owner reaffirms that none may interrupt or delay `A00`–`A06`. Only causally proven alpha MUST fixes, within separately applicable execution authority, may be added to this campaign. Antigravity is to review and propose an execution plan first, with no automatic BUILD launch.
