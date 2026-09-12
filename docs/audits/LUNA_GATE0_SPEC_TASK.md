# Luna Medium Task — Verify Post-Astra Refinement, Promote Safely, Draft Gate-0 Specification

This file is a durable task contract for the next local Codex session.

## Phase A — verify and promote the post-Astra refinement

Work in `/Users/yusuf/Repos/video-intelligence-pipeline`.

1. Fetch current remotes and inspect local status before changing anything.
2. Read `docs/audits/POST_ASTRA_REFINEMENT_HANDOFF.md` from branch `audit/post-astra-six-cycle-refinement`.
3. Verify that the refinement branch is a clean descendant of the current expected `main`; do not assume `main` has not advanced.
4. Inspect the complete diff from the architecture-audit baseline to the refinement branch. Pay special attention to:
   - DeepSeek/Gemini current-capability claims;
   - Gate-0 2 FPS sampling arithmetic;
   - evidence taxonomy;
   - D28 threshold lifecycle;
   - metadata-baseline interpretation;
   - README/AGENTS/spec lifecycle;
   - verifier changes;
   - mixed Astra/Terra provenance disclosure.
5. Run syntax/static checks on the refinement branch, including `bash -n scripts/verify-workspace.sh`, JSON/YAML parsing where relevant, secret checks, report-hash checks, no-source-under-`src/`, and all safe existing verification components that do not require `main`.
6. Fix any defect found on the refinement branch. Do not introduce production code.
7. If and only if the branch is safe and `main` can be advanced without rewriting history, promote by fast-forward only. Never force-push.
8. Push `main`, then run:
   `bash scripts/verify-workspace.sh --require-pushed`
9. Do not proceed to Phase B until the full verifier passes on pushed `main` and local/remote `main` match.

If Phase A fails, stop after preserving diagnostics and report the blocker.

## Phase B — draft the Gate-0 implementation specification

Only after Phase A passes, replace the lifecycle stub in `docs/implementation-spec-v1.1.md` with a **draft specification for review**. This is still planning; do not implement it.

Governing architecture inputs, in order:

1. `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
2. `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
3. `docs/architecture/ASTRA_DECISION_REGISTER.md`
4. `docs/architecture/CANONICAL_CONTRACTS.md`
5. `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
6. `AGENTS.md`

Use Phase-0/0.5 research only for a concrete unresolved implementation question. Do not re-open broad architecture decisions.

### Required specification sections

At minimum define:

- scope, target question, and hard non-goals;
- repository/module layout for Gate 0 only;
- command/CLI surface and exact stage ordering;
- configuration/versioning strategy;
- concrete schemas for every required Gate-0 artifact;
- occurrence/revision/content identity behavior;
- discovery authorization and local-only policy handling;
- ffprobe/hash inventory behavior;
- development/evaluation split inputs;
- query/gold/judgment workflow and blinding controls;
- fixed 4-second half-open windows and deterministic 2 FPS target schedule (`0.0, 0.5, 1.0, ...` relative to window start);
- PTS/time-base capture and VFR-safe frame selection rules;
- metadata-floor baseline implementation contract;
- one local sampled-visual semantic arm interface;
- model-feasibility preflight without freezing an untested model winner;
- vector/representation file format and exact local cosine scoring;
- deterministic tie-breaking;
- metrics and provisional Gate-0 criteria;
- repeatability protocol;
- failure/coverage/invalid-protocol semantics;
- runtime/RAM/disk/latency measurements;
- retention, rollback, cleanup, and provenance/tombstones;
- tests and synthetic fixtures;
- security/secret rules;
- acceptance checklist and execution prerequisites;
- explicit list of prohibited later-gate dependencies.

The specification must be implementation-ready enough that a later coding task does not have to re-decide architecture, but it must preserve genuinely reversible implementation choices and mark execution prerequisites honestly.

### Scope prohibition

Do not create or modify production implementation under `src/` in this task. Do not process real media, download model weights, make provider calls, execute VDF, add Qdrant/LanceDB, add Drive materialization, build a UI, add OTIO/Premiere/rendering/QC, add durable orchestration, or expand to the 400-hour archive.

## Six-cycle specification refinement

After the first complete specification draft, perform six cumulative Builder–Critic cycles with a stable rubric and record them in a new audit ledger. Distinct cycle emphases:

1. requirement and architecture fidelity;
2. schema/interface completeness and internal consistency;
3. temporal/VFR/determinism correctness;
4. experimental validity, leakage, metrics, and repeatability;
5. security/provenance/failure/rollback behavior;
6. implementability, minimalism, testability, and final handoff quality.

Each cycle must identify concrete defects, make justified corrections, rerun regression checks, and record unresolved items. Do not manufacture edits if none are warranted.

## Finish

After the spec refinement:

- run the workspace verifier again;
- verify no production code appeared;
- verify authoritative report integrity and secret checks;
- update `docs/INDEX.md`/README only where lifecycle clarity requires it;
- commit logically and push `main` without force;
- report final SHA, files changed, verifier results, unresolved execution prerequisites, and one explicit verdict:
  `GATE0_SPEC_READY_FOR_IMPLEMENTATION_REVIEW` or `GATE0_SPEC_NEEDS_WORK`.

Do not start implementation even if the spec passes.
