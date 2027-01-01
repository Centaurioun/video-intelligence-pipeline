# VIP post-#309 completion roadmap — evidence reconciliation

- **Date:** 2026-11-23
- **Document status:** `PROPOSED_ROADMAP / DOCS_ONLY`
- **Purpose:** Reconcile the seven candidate work areas and S1–S8 acceptance proposals against current canonical `main`, merged PR #309, Owner product direction, and current evidence.
- **Authority:** This roadmap authorizes no implementation, media access, model download/load, provider request or egress, render/export, Gate promotion, UI artifact/code, or architecture adoption. Work in any such area requires its own current scope and authorization.

## 1. Verified reference points and evidence boundary

| Reference | Verified value | Meaning |
|---|---|---|
| Canonical `main` | `c6c1d040d13a84e88067a66ec6530fb8a9bff797` | Actual PR #309 merge commit; checked against live GitHub and fetched `origin/main`. |
| PR #309 certified candidate | `9abcede0250ca2c85574bfd101ea466f0e5b7446` | Exact source head independently certified for the synthetic M0–M8 scope; distinct from the merge commit. |
| PR #310 initial head | `f992e33527d711fc5a34f681af78624cf3b530ba` | Stale roadmap draft head being reconciled. |
| PR #310 interim closeout readback | `23bec58ebff2781465fc6192d67575aa4689f225` | GitHub confirmed this head before the final closeout-only documentation commits. Consult PR #310 metadata for the live head; its eventual merge SHA is `NOT_OBSERVED`. |

PR #309 is `MERGED`, not open or draft. It integrated the M0–M8 synthetic Reels workflow: multi-occurrence/stream attribution, source-native timing and context handles, distinct nonbinding proposals, rational timeline interchange, offline 5+5 evaluation tooling, CLI journey/recovery, and synthetic adversarial coverage. This is **software and synthetic-fixture evidence**, not acceptance of an authentic archive-to-editor workflow.

The certification record distinguishes the following evidence:

- The bounded synthetic GitHub workflow selects 14 changed test files. Its 126-test local selection passed; GitHub Actions passed on Python 3.11 and 3.14 at the certified candidate.
- The broader 1,682-test verification was a separate independent local certification, not a suite run by every PR workflow.
- CodeScene Code Health Review **FAILED** at the certified candidate. The Owner accepted this scoped maintainability risk for PR #309 integration; follow-up is tracked in [Issue #312](https://github.com/Centaurioun/video-intelligence-pipeline/issues/312). This is not a green aggregate CI/CodeScene result and does not waive future review.
- Seven PyTorch-dependent persistent-index tests remain `NOT_REPRODUCED` in the recorded environment. They are not passes.
- Certified source head, main merge SHA, and roadmap PR head are different identities and must remain so in later receipts.

At the live GitHub check, 11 PRs were open: #310, #306, #289, #284, #283, #274, #272, #271, #250, #231, and #182. Sixteen historic PRs were closed unmerged during earlier triage: #214, #215, #216, #217, #227, #228, #229, #230, #240, #241, #242, #248, #273, #277, #290, and #305. Closing them does not establish that their unique contents were incorporated. Recheck mutable PR states before acting on this snapshot.

### Evidence vocabulary

Use `VERIFIED` only for a bounded claim supported by the cited source, command, or receipt. Use `PROPOSED` for an unadopted design; `PENDING` for an unresolved decision or evidence item; `BLOCKED` only when a required input/authority prevents that specific task; and `NOT_OBSERVED` when the needed real-world behavior has not been observed. The five evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a status, not a sixth evidence class.

Source-native integer PTS/timebase/frame identity, VFR timing, stream identity, occurrence/revision identity, proposal time, timeline time, and rendered-output coordinates are distinct domains. A semantic/model timestamp does not prove an edit boundary. Preserve source bytes and human editorial authority.

### Current Gate status at the verified main snapshot

The repository handoff on this main snapshot records the following bounded maturity state. PR #309 does not change these Gate dispositions:

| Gate | Current recorded status | What it proves / does not prove |
|---|---|---|
| Gate 0 — Diagnostic Retrieval | Synthetic implementation `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`; maturity `M3_SYNTHETIC_READY`. Stage A native macOS CPU feasibility is certified; Stage B is `NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`, with plan revision awaiting Owner approval. No Gate promotion. | Synthetic readiness and Stage-A feasibility only. No real diagnostic run, real archive claim, or Gate promotion. |
| Gate 1 — Representation / Capability | `M3_SYNTHETIC_READY`; real benchmark/model/provider/winner evidence `NOT_OBSERVED`; frontier parked on a validity-bearing Gate-0 terminal receipt. | Synthetic fixture results only; no model/provider winner or real benchmark authorization. |
| Gate 2 — Reliability / Scale | `M3_SYNTHETIC_READY`; certified synthetic M2/M3 evidence; measured real reliability/scale deficit `NOT_OBSERVED`; mechanism justified `NONE`; M4 not authorized/ready; frontier parked. | Synthetic tests and measurements only. No 400-hour or production reliability claim and no rationale yet to adopt a scale mechanism. |
| Gate 3 — Editing / QC | Maturity remains `M1_CONTRACTED`. A local synthetic functional prototype was independently accepted; `M3_SYNTHETIC_READY` is evidence-supported but not promoted, and the Owner promotion ruling is pending. Real/protected media, real editorial decisions, production/export/QC remain `NOT_OBSERVED` and unauthorized. | Accepted bounded synthetic functional behavior only; no real-media edit/export claim or Gate promotion. |

These statuses come from the current [state handoff](01_CURRENT_STATE_AND_HANDOFF.md) and remain subject to the exact Gate-local receipts. A maturity label is not a real-world outcome. In particular, Gate-0 Stage-A feasibility is not D-2/D-3 execution; Gate-1/2 synthetic readiness is not real workload evidence; Gate-3 prototype acceptance is not maturity promotion.

## 2. Seven candidate roadmap blocks

The blocks remain a useful index of work areas. They are not proven exhaustive, all mandatory, or a serial project plan. The primary classification below applies to each block; sub-items may carry additional statuses.

### Block 1 — Integration, handoff, and PR hygiene

**Classification: `VERIFIED_CURRENT_CAPABILITY`** for #309 integration; **remaining handoff synchronization is a bounded documentation task.**

- Verified: #309 is merged at `c6c1d040…`; the source candidate certified was `9abcede…`. The synthetic M0–M8 path is present on `main`.
- Verified: the current open-PR snapshot contains 11 PRs as listed above. Do not describe #309 integration as unfinished or the 1,682 tests as every-PR CI coverage.
- Verified limitation: CodeScene failed and its scoped maintainability risk was accepted for this integration, with follow-up in #312. The earlier PR #266 exception covers a different candidate and its historical 17-file/23-finding set; it is not the #309 result, a global waiver, or a reason to suppress current checks.
- Remaining: keep current handoff/index state aligned after the #309 merge and this roadmap closeout. Review each remaining PR independently; closure of older PRs does not transfer their contents.
- Acceptance for this documentation block: current-main SHA, certified candidate SHA, merge SHA, open-PR snapshot, test evidence, CodeScene status, and the pending PR #310 head are separately stated and linked. No source or test change is part of this roadmap task.

### Block 2 — Authentic retrieval, model, and media evidence

**Classification: `VERIFIED_REMAINING_REQUIREMENT`** for claims about real multi-source product behavior; the proposed sequence and technology choices remain `PROPOSED`.

- M0–M8 synthetic fixtures establish contract and software-path behavior only. Authentic multi-source retrieval quality, selected-stream behavior on real media, real source-native cut boundaries, and a useful real-media Reels proposal remain `NOT_OBSERVED` for this post-#309 product outcome.
- Seven PyTorch-dependent persistent-index tests are `NOT_REPRODUCED`, not passed. This does not itself approve or require a particular PyTorch/model environment.
- SigLIP2, tokenizer/processor/pooling behavior, model weights, Python/runtime version, sampling density, and index implementation must be verified against the exact planned task and evidence. A prior single-video result or a synthetic fake embedder cannot establish multi-source product acceptance. No choice of FAISS, HNSW, fixed FPS, or other stack follows from the 400-hour target alone.
- A real-media pilot requires an identified rights basis, bounded source set, source handling/retention plan, and explicit execution authority. Model acquisition/loading and any provider egress require separate authorization. Preparation of synthetic fixtures, acceptance criteria, and offline code/evidence review may proceed without those grants.
- For a useful vertical slice, predeclare the query/task set, source and stream identity checks, relevance/editorial criteria, timing proof, failure handling, and how the editor judges a candidate useful. Set sample sizes and pass thresholds before observing results; no numeric threshold is adopted here.

### Block 3 — AI diagnostics and human ground truth

**Classification: `OPTIONAL_OR_DEFERRED`** for the prospective 5+5 panel as a general product prerequisite; `PENDING` for the separate historical human-ground-truth study.

- The 5 ChatGPT + 5 Gemini blind-repeat design is a separately governed evaluation direction. It is not automatically required before any useful VIP workflow can be tried, and is not ten independent human experts or accepted gold.
- `AI_CONSENSUS_PROVISIONAL` remains provisional. AI agreement, including 10/10 agreement, must never be presented as `HUMAN_GOLD_ACCEPTED`.
- The historical 59-frame × 3-intent = 177-cell study remains governed by its frozen protocol: two independent human reviewers, adjudication as specified, and explicit acceptance. Its `GOLD_ACCEPTED=false` state must not be repaired retroactively with AI labels.
- If the prospective 5+5 study is chosen, separately approve the exact image/data scope and provider egress, blind packet, model/run identity, response handling, disagreement/uncertainty routing, random consensus audit, human review, and budget. Report candidate coverage, ranking/relevance, and edit utility separately.
- Product acceptance, the frozen human benchmark, and optional AI diagnostic experiments are separate deliverables with separate decisions.

### Block 4 — Timeline interchange and real NLE editability

**Classification: `VERIFIED_REMAINING_REQUIREMENT`** for the human-editable NLE outcome; implementation format and application are `PENDING_OWNER_DECISION`.

- Verified current capability: M4 supplies an exact-rational internal timeline representation and a bounded OTIO-like dictionary/JSON adapter, exercised with synthetic data.
- Recorded status at the certified candidate: `otio_schema_mode="EXPERIMENTAL_OTIO_LIKE"`, `otio_library_verification="NOT_OBSERVED"`, and `external_nle_import="NOT_OBSERVED"`. The roadmap must not convert a past wheel-availability observation into a permanent platform limitation or infer compatibility from a JSON round trip.
- A useful NLE handoff requires a selected target application/version or a justified interchange target, authentic library/tool verification on the supported environment, correct source/stream relinking, preserved source-native timing, and an observed project that opens and remains editable. Test one representative project with VFR/CFR and context handles when the required media and application authority are available.
- Premiere Pro, Resolve, Final Cut Pro, OTIO, FCPXML, FCP7 XML, EDL, Python 3.11/3.12/3.14, and any adapter are candidates to verify, not choices already approved here. Do not write an adapter until a measured compatibility need justifies it.
- A generated synthetic interchange project can support offline preparation. It cannot establish real-media relinking or native NLE editability.

### Block 5 — Gate-3 decisions, human approval, and rendered output

**Classification: `CONDITIONAL_REQUIREMENT`** for direct render/export; source-native timing and human authority remain invariant requirements for any cut-bearing outcome.

- M0–M8 proposal objects are nonbinding. They do not grant `REAL` edit-plan authority or export eligibility.
- Gate-3 synthetic components and a synthetic functional prototype do not establish real-media human editorial decisions, export, or observed QC. Gate maturity/promotion must be stated from its current governing record, not inferred from PR #309 merge.
- Current handoff records unresolved Gate-3 decision families including A-7 and IT-6 and identifies more narrowly scoped decisions. Verify each exact current decision record before planning implementation. Do not copy proposed P2/P2m dispositions as adopted decisions.
- A user may achieve the first useful product outcome by editing a verified project in an NLE. Direct VIP render/export is required only if Owner confirms that delivery path is part of the product acceptance. If required, it separately needs an eligible human-approved plan, explicit render/export authority, source-native timing validation, and observed technical, visual/editorial, and audio QC.
- Music selection or use must follow explicit rights/licensing policy. A file's presence or a generic “royalty-free” label is not permission. No purchase, download, or publication authority is implied.

### Block 6 — Archive-scale reliability

**Classification: `CONDITIONAL_REQUIREMENT`** for claiming the intended ~400-hour archive outcome; performance architecture is deferred until measurement demonstrates a need.

- ~400 hours is an Owner product target, not evidence that a specific sampling rate, vector database, sharding scheme, memory map, or performance threshold is necessary.
- Real 400-hour indexing, query latency, disk/RAM demand, interrupted-run recovery, and incremental update behavior are `NOT_OBSERVED` by synthetic M0–M8 certification.
- Start with a rights-cleared, representative, bounded workload when separately authorized. Record manifest identity, source coverage, runtime/model/configuration, CPU/RAM/disk, indexing throughput, query latency distribution, failures, restart/recovery, and result quality. Establish acceptable envelopes with the Owner before claiming success.
- Increase workload only when the previous measurement answers the next decision. Use synthetic data for engineering limits where it faithfully represents the measured property; do not label synthetic timings as archive performance.
- Consider mmap, sharding, ANN, or incremental indexing only after a measured bottleneck or demonstrated operational failure. Preserve exact-search quality comparison and recovery semantics if an alternative index is later evaluated.

### Block 7 — UX, rights, and maintainability

**Classification: `PENDING_OWNER_DECISION`** for UI design/adoption and implementation; independent design discovery is already a separate parallel activity.

- The Owner has initiated a separate independent UX/UI research and Superpowers brainstorming track. Read-only discovery can proceed in parallel with offline engineering preparation; it does not depend on model/media authorization.
- Product documentation describes a desired operator journey, but the UI design, Figma/Canva artifacts, frontend framework, prototype, and implementation are not approved by this roadmap. Any later design approval and code grant are separate checkpoints.
- Music rights remain an explicit policy requirement wherever music is used. Do not infer rights from social-media availability or local file possession.
- Issue #312 tracks the current #309 CodeScene debt. The PR #266 17-file/23-finding exception is historical and scoped to its own candidate. Neither history nor #312 authorizes automatic refactoring, suppression, threshold changes, or an unbounded cleanup. Reassess maintainability when the tracked triggers or new evidence warrant it.

## 3. Dependency-safe path to a useful human-editable workflow

The shortest evidence-defensible path is an outcome-led sequence with parallel preparation, not Phase A→E as a mandatory serial chain:

1. **Now, in parallel — offline preparation:** keep the post-#309 handoff accurate; define a small representative product task and evidence record; prepare only synthetic or documentation artifacts; continue the separate read-only UX discovery; verify exact OTIO/NLE feasibility with synthetic data if the local environment and existing authority permit. No framework or export format is preselected.
2. **Before authentic execution — Owner decisions and inputs:** determine a bounded, rights-cleared source set, local/egress policy, retention, available runtime and whether model use/download is permitted. Decide whether any Gate-0 experiment is intended; its inputs and D-1/D-2/D-3 authorities remain distinct. This prerequisite applies to work that touches those assets, not to unrelated offline discovery.
3. **First authorized real vertical slice:** measure retrieval and source identity on the smallest representative multi-source workload; validate stream attribution and source-native PTS/VFR intervals; produce a nonbinding, visibly distinct draft; then verify one real NLE handoff if that is the selected human-editing route. Define task count and acceptance thresholds before execution. Keep AI diagnostics and benchmark labeling separate unless they answer a specific decision.
4. **After observed editorial workflow gaps:** fix only evidenced defects. Make direct render/export, Gate-3 decision changes, broader human-gold evaluation, and new UI implementation separate Owner-reviewed work items with exact scope.
5. **Scale after pilot evidence:** extend workload in measured steps toward the ~400-hour target. Choose storage/index changes only when representative measurements show a bottleneck; verify recovery and quality after each justified change.

### Genuine dependency edges

- Authentic retrieval claims depend on authorized data/model use, exact run provenance, and predeclared evaluation criteria.
- Real edit-boundary claims depend on source/stream identity and source-native timing evidence.
- Real NLE acceptance depends on a chosen application/format and an observed import/editability check; it does not depend on running the 5+5 panel.
- Direct export/QC depends on adopted Gate-3 authority/decisions and explicit human/export approval; NLE rough-cut handoff does not automatically require direct render/export.
- Full archive-scale acceptance depends on workload and operational measurements; a small useful pilot need not wait for 400-hour architecture optimization.
- Prospective 5+5 diagnostics and read-only UX design discovery are independent of one another and of the first offline/synthetic preparation. The former requires separately approved provider/data handling before execution.

## 4. S1–S8: proposed evidence groups, not eight automatic hard gates

Before any real acceptance run, record the task population, source set, query/rubric, protocol version, accountable human, evidence artifacts, pass rule, and unresolved authority. Numeric sample counts and acceptance thresholds are `PENDING_OWNER_DECISION` unless already fixed by a governing protocol. The criteria below describe what must be observable; they do not grant permission to produce it.

| Scenario | Evidence group | Status and measurable acceptance shape | Unresolved prerequisites |
|---|---|---|---|
| **S1 — Useful multi-source retrieval and draft** | Essential end-user outcome | On a predeclared authorized task set, report query-level candidate coverage and ranking/relevance against an accepted judging basis; each retained candidate resolves to the correct source occurrence and stream, and a human editor can select/reject it. Record the number of tasks, useful candidates, misses, and editor dispositions. | Rights-cleared representative sources; model/runtime decision; task set/rubric and minimum useful-result rule. |
| **S2 — Identity, safety, and editorial authority** | Essential source/authority controls | Recompute source digests before/after; require zero source-byte mutation; reconcile every clip to source revision, occurrence, stream and source-native timing; record egress/transmission as zero or exactly authorized; proposals remain nonbinding until a named human decision. | Source handling/retention plan, custody evidence, reviewer identity and explicit boundaries. |
| **S3 — Independent retrieval/model evidence** | Performance evidence, separate from product workflow | Freeze query set, labels/judging protocol, model and run config; report candidate coverage, rank/relevance and failure cases separately with denominators and confidence/uncertainty appropriate to the design. Human-gold claims require the accepted human protocol. | Owner-approved evaluation design, representative labels, rights/model authorization. |
| **S4 — Prospective 5+5 AI diagnostic** | Optional diagnostic experiment | If selected, report all 10 session/run identities, completeness, within-family and cross-family disagreement, uncertainty, missing observations, blind-review routing, random consensus audit, and human disposition. Never count AI consensus as accepted gold. | Separate provider egress and image scope; frozen blind packet/rubric; budget and review plan. |
| **S5 — Real NLE interoperability** | Essential for the stated human-editable delivery route | On at least one agreed representative project, record application/version and interchange tool/version; show successful open, source relinking, correct clip order and timing, editable trim/handle behavior, save/reopen, and any VFR limitations. State failures rather than silently substituting formats. | Owner target NLE/format decision; authentic library/application availability; authorized representative media. |
| **S6 — Scale and operational reliability** | Conditional for archive-scale claim | For a frozen workload whose hours/source count are declared, measure coverage, elapsed indexing time, throughput, peak RAM, disk use, query p50/p95/p99, interruption recovery, and incremental-update correctness. Compare each measure to thresholds approved before the run. | Rights/authorization for the corpus; workload manifest; Owner-approved resource/latency/recovery envelopes. |
| **S7 — Human-approved export and QC** | Conditional on direct render/export being in approved product scope | If included, require an eligible human-approved plan and authorized render; verify output identity, codec, dimensions, duration, timing, audio/video sync and technical failures; separately record human visual/editorial and audio review outcomes. | Direct-export decision, Gate-3 decisions/authority, source/media/export rights, QC protocol and human approver. |
| **S8 — Editorial time saved** | Product value measurement | Use matched or counterbalanced comparable tasks; record baseline manual search/edit time and VIP-assisted time, active editor effort, candidate acceptance/rejection, rework and task completion. Report paired differences and uncertainty; agree beforehand what improvement would be useful. | Representative editor/tasks, comparable baseline, measurement protocol and Owner-defined useful-effect threshold. |

S1/S2/S5 are central to the stated human-editable workflow, with S5 conditional on the delivery format being an NLE project. S3 is separate evidence that informs trust and product choices. S4 is optional unless a specific decision requires it. S6 applies to a claim of full archive support, not to a bounded pilot. S7 applies only if direct output generation is approved as a product outcome. S8 measures value; a threshold must be chosen before results are known.

## 5. Explicit Owner decisions still open

1. Which real source set, rights basis, local processing boundary, retention period, and execution host (if any) may be used for the first authentic workflow evidence?
2. Is the next evidence task a separate Gate-0 experiment, a product-oriented retrieval/editability pilot, or both as separately scoped work? What D-1/D-2/D-3 decisions apply to any Gate-0 run?
3. Which model/runtime is justified for the task, and is local model acquisition/load authorized? Any cloud/provider processing requires a separate explicit egress decision.
4. Which NLE/application/version and interchange route should be the first real interoperability target?
5. Is direct VIP rendering/export/QC part of the required product outcome, or is an NLE-editable rough cut sufficient for the first useful workflow?
6. Which exact pending Gate-3 decisions (including A-7 and IT-6, if applicable) need an Owner ruling for the selected workflow? No proposal in this roadmap is adopted.
7. Should and when should the prospective 5+5 diagnostic run? How does it relate to, but remain separate from, the frozen 177-cell human-ground-truth protocol?
8. What task counts and pass thresholds define useful retrieval, editorial acceptance, NLE compatibility, resource limits, and measurable time savings?
9. After the separate UX research, what design should be approved before any interface artifact or implementation is authorized?
10. What music/licensing rules apply to a workflow that includes music suggestions or use?

## 6. Source records

- [Owner product outcome and AI evaluation design](../superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md)
- [ADR-0004 — Owner Reels outcome and AI-assisted review](../decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md)
- [Project charter](00_PROJECT_CHARTER.md)
- [Current state and handoff](01_CURRENT_STATE_AND_HANDOFF.md)
- [State maintenance protocol](STATE_MAINTENANCE_PROTOCOL.md)
- [PR #309 certification ledger](https://github.com/Centaurioun/video-intelligence-pipeline/blob/952b7ff1c45e093ddba2e5593d40c04bfa02cb4c/docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/ledger.md)
- [PR #309](https://github.com/Centaurioun/video-intelligence-pipeline/pull/309), [PR #310](https://github.com/Centaurioun/video-intelligence-pipeline/pull/310), [Issue #311](https://github.com/Centaurioun/video-intelligence-pipeline/issues/311), and [Issue #312](https://github.com/Centaurioun/video-intelligence-pipeline/issues/312)

**Closeout note:** Initial roadmap head: `f992e33527d711fc5a34f681af78624cf3b530ba`. An interim GitHub readback confirmed PR #310 was `OPEN / DRAFT` at `23bec58ebff2781465fc6192d67575aa4689f225`, based on canonical main `c6c1d040d13a84e88067a66ec6530fb8a9bff797`; later closeout-only documentation commits advanced the branch. Consult PR #310 metadata for its current head. A future merge SHA remains `NOT_OBSERVED`. This document is not itself a Gate decision, product acceptance, or implementation plan.
