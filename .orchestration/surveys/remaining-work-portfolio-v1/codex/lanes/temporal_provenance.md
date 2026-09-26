# Temporal and provenance survey

- PORTFOLIO_ID: `remaining-work-portfolio-v1`
- GOAL_ID: `codex-remaining-work-survey-v1`
- LANE_ID: `temporal_provenance`
- Base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Survey branch: `planning/remaining-work-survey-codex-v1`
- Write scope: this report only

## Question

What temporal, source-identity, evidence, and artifact-provenance contracts are present, what is established versus unobserved, and what remaining work/shared surfaces/dependencies follow?

## Inspected refs/files

**Current contract/handoff:** `docs/INDEX.md`; `docs/architecture/CANONICAL_CONTRACTS.md`; `docs/architecture/ASTRA_DECISION_REGISTER.md`; `docs/implementation-spec-v1.1.md`; `docs/implementation-spec-v1.1.1-erratum.md`; `docs/plans/2026-09-12-gate0-implementation.md`; `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`.

**Implementation/evidence:** `src/gate0/{identity,inventory,temporal}.py`; `src/gate0/adapters/decoder.py`; `tests/gate0/media/{test_pts,test_sampler}.py`; `tests/gate0/fixtures/{catalog.json,golden/temporal.json}`; `schemas/gate0/{source_manifest,window_sample_manifest,run_manifest}.json`; `docs/gate0/implementation-receipt.md`; `docs/agent-runs/run-20260912-issue12/{ledger.md,lanes/t05-temporal.md}`; `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/ledger.md`; `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`; `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md`.

## VERIFIED (documentary/current-base observations)

- **Fact — global contract:** canonical identity is an opaque record ID; path/remote ID is a locator, content digest asserts byte equality only, and source occurrence/custody remains distinct from revision/content identity. Derived assertions/artifacts link to revision, inputs, producer attempt, and applicable policy. Canonical evidence is assertion-level with five distinct classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`); `NOT_OBSERVED` is availability/status, not a class. See `docs/architecture/CANONICAL_CONTRACTS.md` §§1–3, `docs/architecture/ASTRA_DECISION_REGISTER.md` D06–D10, `AGENTS.md` §§6–7, 10, 13.
- **Fact — typed temporal domains:** intervals carry revision, stream, domain, origin, endpoints, endpoint rule, time base/rate or mapping, precision, evidence refs, and producer attempt. Domains distinguish semantic seconds, technical windows, matched offsets, source PTS/frame, proxy, timeline, and rendered output. Half-open intervals are default. VFR frame position cannot be inferred from seconds × nominal FPS. Semantic/model/audio timestamps remain candidate evidence; deterministic source-native PTS/frame mapping plus measurement derivation is required for refinement, and refinement alone does not establish event boundaries or editorial approval. `CANONICAL_CONTRACTS.md` §4 and bootstrap handoff §§4–5.
- **Fact — Gate-0 concrete implementation:** `src/gate0/identity.py` provides SHA-256 byte/JSON digests and opaque IDs. `inventory.py` records byte count/digest, stream refs, probe ref, occurrence/revision/content IDs, custody, and selected stream in synthetic/local inventory. `temporal.py` uses rational arithmetic and 4-second half-open windows with eight half-second target slots, normalizes PTS against an origin/time base, preserves presentation-order selection, rejects mixed time bases, distinguishes missing PTS/tie evidence, serializes stream/DTS/frame/source-frame identity and conserves target slots. Tests directly cover nonzero origin/non-unit time base, boundary behavior, B-frame/presentation-order case, equal PTS, missing tie, repeated frames, mixed time bases, missing PTS, and EOF. See the cited source and `tests/gate0/media/*`.
- **Fact — Gate-0 completion boundary:** the receipt records synthetic-only T00–T11 evidence and says real decoder/media behavior is `NOT_OBSERVED`; no real archive, provider, model inference, cloud call, or later-gate run is implied. Issue #12 ledger records T05 fixture/golden checks passed. Issue #14 later closes launcher evidence on a candidate, but Linux bwrap/Python process-boundary execution stays `NOT_OBSERVED`. This is not evidence that all temporal runtime paths are validated.
- **Fact — newer vertical slice:** the FVS ledger reports source-native refinement and persisted verifier work integrated; its actual CFR/VFR CLI checks and Gate-3 synthetic test are recorded as passing. The ledger separately reports synthetic coordinator fabrication was a blocker, followed by source-chain/receipt diagnostics and integration of the authoritative Gate-3 receipt chain. This supersedes the ledger's earlier blocker, but does not promote a Gate or authorize archive execution. The canonical handoff and experiment records continue to distinguish measured facts from candidate semantic timestamps.
- **Fact — authority/ownership:** Gate-0’s 13 artifacts have single owners; typed temporal records are canonically owned by their claim-bearing artifact (source manifest, gold events, or sample manifest); run attempts/config/artifact digests live in run manifest. Erratum 1.1.1 makes `policy_decisions.jsonl` sole owner of discovery and processing policy decisions and limits discovery rows to a policy-decision ID reference. See spec §§2–3 and erratum §§Authority and serialization, Cardinality.

## PENDING / NOT_OBSERVED

- **Fact:** real-media Gate-0 decoder execution, actual archive coverage/scale, and model/provider feasibility remain `NOT_OBSERVED` in `docs/gate0/implementation-receipt.md`; the seven-fixture Gate-0 oracle is synthetic.
- **Fact:** observed real-media semantic spike evidence exists historically, but the spike explicitly is not a Gate benchmark or exact-boundary validation. It used a fixed real video and local model; semantic retrieval timestamps were candidate-only. `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`.
- **Fact:** persistent index evidence is a separate experimental lineage, not current production architecture or gate promotion (`docs/INDEX.md`; `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md`). The earlier ledger snapshot says tasks not started, while `docs/INDEX.md` summarizes later implementation and benchmark outcomes. Treat the early attempt-0 statements as stale/superseded; use the later canonical reconciliation linked from `docs/INDEX.md` for its terminal state.
- **Fact:** no evidence in inspected files establishes product-wide assertion provenance coverage or runtime validation of every mapping hop across source PTS → frame → proxy → timeline → rendered output. The architecture specifies those typed domains and mapping obligations; project-wide closure should be inspected/verified before claiming them complete.
- **Fact:** `docs/agent-runs/run-20260912-issue12/ledger.md` reports whole-branch recertification NEEDS_WORK on stage-order enforcement and verifier/closure gaps, in addition to unavailable host launcher enforcement. It states bounded remediation was exhausted for that run. The subsequent Issue #14 receipt closes the launcher evidence candidate, but the reviewed issue12 stage-order/verifier gaps should not be declared closed without current targeted evidence.
- **NOT_OBSERVED:** no formal machine-readable Problem IDs were present in the scoped Gate-0/FVS evidence inspected. The issue12 carry-forward findings are prose dispositions, not IDs. Do not invent IDs; portfolio root can create IDs if the current problem ledger requires them.

## Stale or superseded evidence

- `docs/implementation-spec-v1.1.md` header says draft/review and no implementation approval. That status is superseded by the explicit Issue #12/Issue #14 implementation receipts and narrow authorization records for the bounded Gate-0 work; it remains normative for contract details under the erratum.
- `docs/implementation-spec-v1.1.1-erratum.md` header says “ready for explicit user execution approval”; the later user authorization named in `AGENTS.md` §14 and implementation authorization record supersede that pre-approval status only for its narrow scope.
- `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/ledger.md` contains an earlier synthetic-fabrication blocker, then a closure continuation and final whole-branch PASS. Read chronological sections: do not report the earlier blocker as current terminal state.
- The persistent-index attempt-0 ledger is explicitly a clean non-start snapshot, and its implementation status is later superseded by terminal implementation and reconciliation documents referenced from `docs/INDEX.md`.

## Remaining-work, shared-contract, dependency, and parallelism implications

- **Recommendation:** treat typed provenance/domain/mapping rules as shared contracts. Any extension of interval fields, frame identity, origin/time-base rules, or evidence-class semantics touches `CANONICAL_CONTRACTS.md`, Gate-0 schemas/spec, Gate-3 ingress/refinement/mapping/relations, fixtures, and verifiers. Assign one integrator/contract owner; do not parallelize independent schema owners over the same surface.
- **Recommendation:** do not reopen Gate-0 temporal sampling absent a concrete failing oracle. The current scope has exact synthetic tests and seven-fixture goldens. If remaining authorized work needs runtime closure, split it into (a) static/spec/fixture closure and (b) bounded local synthetic/CFR/VFR adapter verification; real archive, provider/model, or later-gate execution requires its own authority.
- **Fact/inference:** FVS consumers depend on a trustworthy source revision and measured source-native interval before refinement can feed editorial decisions/plan placement; plan/placement then requires mapping artifacts for coordinate changes. Therefore inventory/source chain → refinement → receipt/verifier → downstream edit-plan consumers is dependency-ordered. Independent contract audit or verifier coverage mapping can proceed in parallel with read-only, non-overlapping ownership.
- **Recommendation:** candidate Goal should name exact source/provenance records and runtime boundary, first reconcile the latest FVS and canonical-main handoff, then inventory verifier closure against the current branch. Avoid broad archive validation as an inferred next step; current authority excludes it.
- **Shared surfaces:** `src/gate0/identity.py`, `src/gate0/inventory.py`, `src/gate0/temporal.py`, schemas and canonical artifact owners; Gate-3 `src/gate3/ingress.py`, `refinement.py`, `mapping.py`, `relations.py`, `temporal.py`, `plan.py`, plus receipt/verifier and CFR/VFR fixtures. Any cross-gate change must preserve the immutable revision and typed-coordinate join keys.

## Open Problem IDs

- None observed in the scoped source records. Candidate carry-forward issue descriptions (not registered IDs): (1) re-evaluate issue12 stage-order/verifier closure against current state; (2) identify any unverified project-wide mapping/provenance hops before claiming end-to-end temporal closure. Do not duplicate/create formal Problems without checking the portfolio Problem registry.

## Follow-up questions for portfolio root

1. Does the current portfolio define a canonical Problem registry/path that should receive the two candidate carry-forwards above?
2. Is the next Goal limited to Gate-0/Rev-18, or does its authorized scope include the already integrated FVS/Gate-3 closure path?
3. Which current execution branch/head is the integration target for any verifier-closure work, given the evidence records span multiple historical milestone branches?

## Run status

- STATUS: COMPLETE
- BASE_SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- HEAD_SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986` (report-only uncommitted working-tree change)
- CHANGED_PATHS: `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/temporal_provenance.md`
- OPEN_PROBLEM_IDS: none observed
- BLOCKER: none
