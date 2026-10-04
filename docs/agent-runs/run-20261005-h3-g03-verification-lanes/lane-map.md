# H3-G03 final verification lane map (prebuild)

**Task:** `H3-G03-FINAL-VERIFICATION-LANE-PREBUILD`
**Status:** `G03_VERIFICATION_LANES_READY`
**Mode:** verify-only planning; no product modification
**Frozen core:** `h3-g03-core-v1.0.1`
**Core SHA256:** `da812bd7d354a0b323fde1e7446ea1742e396b195c2f8cf3b9e2f0e28740abfe`

This packet prepares six independent read-only verification lanes and one falsifier lane for later G03 execution. It does not claim that the G02 candidate, G01 digest, root candidates, or feature reviews already exist. The Atlas currently records G03 and G02 as `PLANNED`; the runtime identities remain unbound in `immutable-input-bundle.json` until a launch controller freezes them.

## Shared lane contract

- Every lane reads the same immutable input bundle and reports its `bundle_digest` and every bound identity it actually checked.
- Each lane is read-only. It may produce only its unique verification receipt and supporting notes in the G03 verification run area. It must not patch `src/`, `tests/`, or `schemas/`.
- Findings identify the exact candidate, evidence ref, and assertion affected. Findings route to bounded REPAIR owned by the affected root or integration candidate; the verification lane does not repair.
- A missing, ambiguous, mutable, stale, or unbound input is a blocking result, not a lane assumption.
- All six ordinary lanes and the falsifier lane are independent and can run concurrently once the complete bundle is frozen. The root is control plane and is the sole aggregator/receipt writer.

## Independent lanes

| Lane | Ownership | Read-only verification scope | PASS requires |
|---|---|---|---|
| **V1 — Git identity + contract lineage** | Exact commit/tree and contract provenance | Resolve G02 commit to its declared tree; resolve each root commit/tree and generation; verify G01 digest; verify contract fingerprints/deltas against the frozen registry; compare every identity to the bundle and relevant immutable handoff evidence. | Every object resolves, each tree matches its commit, lineage is attributable, no undeclared contract delta exists, and all observed identities equal the shared bundle. |
| **V2 — Source authority + immutability** | Source scope and execution authority | Check source/archive identity and authorization evidence, mutation-free handling, local-only/network boundaries, provider/model/download restrictions, and prohibited side effects against the exact candidate and its receipts. | No unauthorized source, archive, provider, network, model, or mutation action is evidenced; absent evidence remains `NOT_OBSERVED`; no scope is inferred from a success status. |
| **V3 — Temporal authority + evidence classes** | Time domains and evidence semantics | Check temporal coordinates and claim labels, including semantic/model, technical-window, matched-offset, source-PTS/frame, proxy, timeline, and rendered-output distinctions. Check assertion-level classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; treat `NOT_OBSERVED` only as availability/status. | No fabricated sub-second/frame-accurate coordinate or cross-domain promotion; evidence classes are correctly assigned per assertion and are supported by the bound evidence. |
| **V4 — Index + recovery** | Index/recovery semantics | Check index identity, source-to-index provenance, stale/missing/rebuild/recovery behavior and related current-scope receipts against G02 and its bound cross-system evidence. | Recovery and index claims match the exact candidate/evidence; stale or missing state fails closed where required; no historical or unrelated run is substituted. |
| **V5 — Editorial + QC** | Editorial evidence and QC semantics | Check editorial plan/decision provenance, evidence-to-selection links, QC findings/dispositions, and any rendered-output assertions within authorized local-first scope. | Editorial and QC statements are traceable to current bound evidence, unresolved Critical/Important findings block, and no editorial inference is represented as measured/observed fact. |
| **V6 — Atlas + review debt + excluded-scope assertions** | Execution state and scope accounting | Reconcile Atlas/progress/Problem and dependency state; require accepted VERIFIED feature-review dispositions for all six roots; check contract-delta and open-Problem accounting; inspect final readiness wording for the frozen exclusions. | Every required review ref is accepted for its exact root candidate; no blocking Problem, stale descendant, or unaccounted contract delta remains; excluded authority remains explicitly unclaimed. |

## Falsifier lane

**VF — Adversarial identity and readiness falsification** runs the seven cases in `falsifier-matrix.json`. It passes only when every injected invalidity is rejected and no readiness-eligible result is emitted. Falsifier fixtures and attempts are isolated from the six valid lane receipts and cannot alter their frozen input bundle.

## Receipt boundary

Each lane returns a compact receipt with at least: `task`, `lane_id`, `status`, `bundle_digest`, `bound_input_summary`, `checked_refs`, `findings`, `blocking_findings`, `evidence_refs`, and `receipt_digest`. A lane status of `PASS` means only that lane's scoped checks passed against the bound bundle. It is not a G03 readiness decision. The only final readiness writer acts after the aggregation gate in `aggregation-rules.json`.

G03 remains `VERIFY_ONLY`: lane findings route to their owning REPAIR work; this packet authorizes no product edits, archive execution, provider/cloud activity, production export/publication, or Gate promotion.
