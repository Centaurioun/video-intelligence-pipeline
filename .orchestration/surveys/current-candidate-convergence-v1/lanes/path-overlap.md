# Goal C lane: candidate changed-path overlap

- Lane: `PATH-OVERLAP` (textual path and preliminary interface overlap survey)
- Frozen base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Branch: `survey/ccv1-path-overlap`
- Ref refresh: `git fetch --prune origin` succeeded; `origin/main` and this lane base resolved to the frozen SHA.
- Scope: R1–R4 repairs; Root-O authority-boundary candidate; Gate-0 recovery; semantic core, multi-source, persistent-index, VIP-FVS, and editorial candidates; related Root-I/K/M snapshots for comparison.
- Boundary: file path intersection is mechanical evidence only. The API/schema notes below are likely overlap signals from names, artifacts, and recorded descriptions, not a full semantic audit. A path intersection does not establish incompatible edits. Dependencies are called hard only when lineage or candidate records explicitly support them.

## Candidate refs and changed-path counts

Counts use `git diff --name-only BASE...REF`, so they describe files changed from the merge base snapshot at the frozen base. Candidate sets include historical/supporting records as well as product paths; pairwise matrices below call out product-relevant paths separately.

| Candidate | Ref / head | Changed paths |
|---|---|---:|
| Root-I (contains repairs R1–R4) | `origin/execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure` / `9a71350365d94e296255991d9628aeaf213bf459` | 98 |
| Root-O authority-boundary remediation | `origin/execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1` / `13e42a16aaae9ee117abd30059bf56079617695d` | 552 |
| Gate-0 recovery v2 | `origin/execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2` / `84117b6892f9dfa8ec22cd16538c5cdb2f2971ca` | 412 |
| Semantic core | `origin/execution/execution-portfolio-20260924-v1/semantic-core` / `c308fe2b8e2a942bbe995e454c044c284de1b1f4` | 28 |
| Multi-source operational path | `origin/execution/execution-portfolio-20260924-v1/multisource-operational-path` / `6ce41c7a9204eadace99b552af2b384a78a2cafb` | 33 |
| Persistent-index historical candidate | `experiment/persistent-local-semantic-index-v1` / `93f5d362091555937bf00ed221bb8dc24d656573` | 217 |
| VIP-FVS-012 remediation | `origin/execution/software-architecture-completion-20260925-v1/root-o-remediation-vipfvs-012` / `e3b9aeb961b0c466abb48c5ac3815b61205a3347` | 544 |
| Editorial pipeline | `origin/execution/execution-portfolio-20260924-v1/editorial-pipeline` / `332bce40bae94a636d32e02f82b8467d8ae41645` | 29 |
| Root-K semantic/multi-source closure | `origin/execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure` / `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` | 41 |
| Root-M editorial/render/QC closure | `origin/execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure` / `b6265e3d758b7d66937852165f7432f78b22a170` | 105 |

R1–R4 are documented in `.orchestration/software-architecture-completion-20260925-v1/goals/root-i/problems/repair-R1.json` through `repair-R4.json` on the Root-I ref. The exact lane-owned paths are:

| Repair | Paths |
|---|---|
| R1 | `src/gate0/launcher_attestation.py`; `src/gate0/cli.py`; `src/gate0/stages/preflight.py`; `tests/gate0/unit/test_launcher_command_safety.py`; `tests/gate0/integration/test_sandbox_identity_binding.py` |
| R2 | `src/gate0/adapters/decoder.py`; `tests/gate0/unit/test_tool_identity.py` |
| R3 | `schemas/gate0/run_manifest.json`; `schemas/gate0/runtime_and_failure_ledger.json`; `scripts/verify-gate0.py`; `tests/gate0/unit/test_schema_validator_fidelity.py` |
| R4 | `src/gate0/temporal.py`; `tests/gate0/unit/test_temporal_identifier_conformance.py` |

No exact path is shared among R1–R4 declared file lists. Each R1, R2, R3, and R4 list is fully contained in Root-I's changed paths and also intersects Root-O's changed tree at exactly that listed set (5, 2, 4, and 2 paths respectively). Root-O's base-relative diff is much broader than its tip-only diff; this comparison is not a claim all 552 files were edited by its latest remediation commits.

## Product-path overlap matrix

Counts and examples below use only shared paths under `src/`, `schemas/`, `scripts/`, `tests/`, or `experiments/`. `0` means no shared path in those prefixes. Documentation/orchestration overlap is excluded. The counts are mechanically computed from frozen-base three-dot diff name lists.

|  | Root-I | Root-O | G0 recovery | Semantic | Multi-source | Persistent | VIP-FVS-012 | Editorial | Root-K | Root-M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Root-I | — | 39 | 1 | 0 | 0 | 1 | 39 | 0 | 0 | 0 |
| Root-O | 39 | — | 1 | 11 | 15 | 9 | 190 | 9 | 21 | 45 |
| G0 recovery | 1 | 1 | — | 0 | 0 | 90 | 1 | 0 | 0 | 0 |
| Semantic | 0 | 11 | 0 | — | 11 | 6 | 11 | 0 | 11 | 0 |
| Multi-source | 0 | 15 | 0 | 11 | — | 6 | 15 | 0 | 15 | 0 |
| Persistent | 1 | 9 | 90 | 6 | 6 | — | 9 | 0 | 6 | 0 |
| VIP-FVS-012 | 39 | 190 | 1 | 11 | 15 | 9 | — | 9 | 21 | 45 |
| Editorial | 0 | 9 | 0 | 0 | 0 | 0 | 9 | — | 0 | 9 |
| Root-K | 0 | 21 | 0 | 11 | 15 | 6 | 21 | 0 | — | 0 |
| Root-M | 0 | 45 | 0 | 0 | 0 | 0 | 45 | 9 | 0 | — |

Representative exact overlaps:

- Root-I ↔ Root-O / VIP-FVS-012: Gate-0 interfaces and artifacts including `schemas/gate0/{policy_decisions,ranked_candidates,run_manifest,runtime_and_failure_ledger,window_sample_manifest}.json`, `scripts/verify-gate0.py`, and `src/gate0/{adapters/decoder.py,arms/semantic.py,cli.py,contracts/validator.py,launcher_attestation.py,stages/preflight.py,temporal.py}`. The four repair-specific intersections are enumerated above.
- Root-O ↔ semantic core / multi-source / Root-K: shared persistent-index modules and VIP-FVS service surfaces, including `experiments/persistent_local_index/{indexer,search,storage}.py`, `src/vip_fvs/{cli,coordinator,local_semantic,retrieval_adapter,source_adapter}.py`, and associated tests.
- Semantic ↔ multi-source / Root-K: 11 shared paths, including persistent-index `indexer.py`, `search.py`, `storage.py`, `src/vip_fvs/local_semantic.py`, and `src/vip_fvs/retrieval_adapter.py` with tests.
- Gate-0 recovery ↔ persistent-index: 90 shared product paths, concentrated in Gate-0 feasibility/platform scripts, schemas, and adapters. This appears to be historical Gate-0 work in the persistent candidate's accumulated tree, not evidence that the current persistent-index feature depends on recovery changes.
- Root-O / VIP-FVS-012 ↔ editorial / Root-M: 9 paths for editorial and 45 paths for Root-M, including `schemas/vip_fvs/human_decision.json`, `src/vip_fvs/editorial_plan.py`, `src/vip_fvs/human_decision.py`, `src/gate3/functional_prototype.py`, and `src/gate3/render_adapter.py`.

## Preliminary API/schema/semantic overlap signals

These are likely touchpoints inferred from artifact names and candidate summaries; no full signature, schema, or behavior comparison was performed.

- **R1 / Root-O authority boundary:** both touch CLI, preflight, attestation, and integration-test surfaces. Root-I R1 documents shell-safe launcher probing and binding the declared binary identity to the configured sandbox. Root-O's recorded authority remediation validates authorization at semantic service entry, enforces service-entry checks, validates CLI artifacts, and revalidates before publication. Their shared `src/gate0/cli.py` and preflight-related entry surfaces warrant call-chain reconciliation before combining.
- **R2 / Root-O and G0 recovery:** R2 edits decoder identity/tool identity; likely relates to provenance and media/tool identity consumers. The path matrix shows overlap with Root-O (`src/gate0/adapters/decoder.py`, tool identity test) but only the shared `tests/gate0/conftest.py` for the G0 recovery candidate. No direct hard dependency established.
- **R3 / Root-O:** both touch Gate-0 manifest/ledger schemas and verifier. This is a likely schema contract/versioning overlap; inspect exact required properties and verifier validation behavior before integration.
- **R4 / Root-O temporal remediation:** both touch temporal code and temporal conformance tests. Root-I R4 records ID encoding/validation fixes while retaining sample-selection payload semantics; Root-O's separate R1 timestamp issue concerns ffprobe parsing/fallback. Similar module surface does not prove semantic conflict; compare function-level hunks and locked temporal contracts.
- **Semantic / multi-source / persistent:** direct shared paths establish a common local semantic retrieval and persistent-index surface. Likely contracts include embedding/model-space identity, index metadata/storage format, source revision identity, resume determinism, and retrieval adapter inputs/outputs. These are inferred candidate audit topics, not verified incompatibilities.
- **VIP-FVS / editorial / Root-M:** shared editorial plan, human-decision schema, Gate-3 render adapter/prototype, and related tests indicate direct contract overlap around plan revision, decision authority, admission/rendering, QC, and receipt semantics. Exact ownership and lineage matter because Root-M and Root-O trees include accumulated historical work.
- **Gate-0 recovery / persistent-index:** despite 90 shared product paths, overlap appears to be broad inherited Gate-0 feasibility and adapter work; file-name intersection alone is especially weak evidence of feature-level dependency here.

## Explicit dependency evidence

- `origin/execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure` is an ancestor of `.../root-l-gate2-reliability-completion` per the lineage survey; this is explicit sequencing/lineage evidence for Root-K before Root-L, but does not establish a dependency among the separately named semantic, multi-source, or persistent refs here.
- Root-O's own survey records Root-O remediation candidates as sibling/diverged histories and requires exact-head verification and fresh recertification; it does not accept them as closed. No cross-family hard dependency is established by the path matrix alone.
- No hard dependency between R1–R4 lanes is evident from their declared path lists: they are disjoint. Candidate-level Root-I vs Root-O overlap is real at the file level, but dependency/order is `NOT_ESTABLISHED` by this survey.
- Candidate ref ancestry, path overlap, or common artifacts do not prove active worktree liveness, acceptance, or test status.

## Reproduction

- `git fetch --prune origin`
- `git diff --name-only 72c71b7474968fa2dc88ecf9145489226a4cc986...<candidate-ref>`
- Pairwise set intersections were computed from those name lists, filtered to product prefixes listed above.
- R1–R4 file ownership was read from the four `repair-R*.json` records at the Root-I candidate head.
