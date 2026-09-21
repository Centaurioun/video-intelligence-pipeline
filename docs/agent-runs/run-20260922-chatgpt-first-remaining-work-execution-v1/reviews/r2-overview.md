# R2 Cold Review Overview — Lanes B and D

## Review identity

- Reviewer: `R2` — fresh independent ChatGPT/Sol cold reviewer.
- Review branch: `review/chatgpt-b-d-v1`.
- Review base: canonical `main@12e3b199591511f46c9e885008ad69237f462fb7`.
- Immutable planning authority: `c79452810718f114e3b21beed01756c602e41f27`.
- Frozen Lane B head: `c3224e0c900ffba91a16cc3a59353b25a47c1ec1`.
- Frozen Lane D head: `42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8`.
- Gate-1 controller re-fetched current: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`.
- Gate-3 controller re-fetched current: `controller/gate3/portfolio-v1@af60ab8d42c481dbbd2ecb141f3d130ab16accc1`.

The controller refs have not moved from the refs recorded by the frozen lanes. Current canonical main also remains exactly the lanes' `BASE_MAIN`. Therefore no execution-time/current-authority split is required for this review.

## Verdicts

| Lane | Verdict | Synthesis safety |
| --- | --- | --- |
| B — Gate-1 preparation | **NEEDS_WORK** | Do not treat B as synthesis-ready until the evidence-template taxonomy defect is corrected and targeted re-review confirms it. |
| D — Gate-3 preparation | **PASS_WITH_FINDINGS** | Safe for later synthesis if the non-blocking provenance/capability findings in this review are carried forward explicitly. |

## Blocking finding

### R2-B-01 — `NOT_OBSERVED` is placed in an `evidence_class` field

Lane B's `evidence-templates.md` correctly states that `NOT_OBSERVED` is a state marker, not an evidence class, but two templates nevertheless serialize:

`evidence_class: NOT_OBSERVED`

This occurs in the negative/failure record and the assertion-level evidence record. That contradicts the project-wide evidence taxonomy and creates a machine-copyable future template that can silently encode an invalid evidence class.

Minimal correction: retain `state: NOT_OBSERVED` (or equivalent availability state) and make `evidence_class` absent/null/unassigned until one of the five canonical classes is actually observed. Do not invent a sixth evidence class.

## Non-blocking findings

- **R2-B-02 — capability partition is over-Mac-local.** B-C01, B-C06 and B-C07 contain repository-static or portable portions that should be split from their genuinely local-runtime portions before F synthesis allocates residual Codex work. B-C05 is provider-execution dependent after owner authorization, but is not intrinsically a macOS fact.
- **R2-D-01 — dependency-aware residual proof should be made explicit.** D correctly found the main residual-bearing files byte-identical, but one imported Gate-3 dependency, `src/gate3/container.py`, changed between accepted functional SHA `1eddef9e...` and current main: blob `58e6f7cc...` -> `dc8b8ef7...`. R2 checked the semantic delta: current main projects `pts_ticks` in presentation order. It strengthens timing behavior but does not close F-1 through F-5. D's ruling survives, but the dependency audit should be recorded rather than relying on byte identity alone.
- **R2-D-02 — no dedicated Lane-D run manifest exists.** The D plan required `PLANNING_REF` and `BASE_MAIN` to be recorded in a run manifest. D records them in `current-state.md` and `summary.md`, so provenance is reconstructable, but the planned manifest artifact is missing.
- **R2-D-03 — O-1 is correctly owner-gated as a reopening decision, not necessarily new architecture.** Current Gate-3 controller authority explicitly requires separate owner authorization before an F-1...F-5 repair epoch. After that reopening, F-1/F-3/F-5 are ordinary fixes to already-frozen behavior, F-4 is principally a measurement/runtime closure, and F-2 can remain an ordinary FR-15 repair if it stays within the existing contract. Only a mechanism that widens interfaces/architecture needs a new design approval.

## Confirmed strengths

### Lane B

- Current Gate-1 authority is correctly reconstructed as `M3_SYNTHETIC_READY` with certified candidate `2db80cdc666ef28e00e078db53d107b00a2bd41c`.
- Real benchmark, real model/provider result and winner remain `NOT_OBSERVED`.
- The exact upstream prerequisite is correctly preserved as an accepted terminal validity-bearing Gate-0 result/receipt SHA plus subsequent owner authorization for the real Gate-1 scope.
- Mainline FVS is reasonably classified `PARTIALLY_INFORMS` only for bounded workflow/evidence-plumbing and local-real feasibility. It does **not** satisfy the Gate-0 prerequisite, create a Gate-1 score, or establish a winner.
- The metric contract is neutral: no candidate-specific primary metric, hidden weighted composite, post-hoc metric choice, local/provider fallback asymmetry, silent omission dropping, synthetic Hit@K inheritance, or independence assumption is frozen.
- Controller/main divergence is real: compare from current main to Gate-1 controller is divergent, 20 commits ahead and 75 behind. B does not recommend bypassing controlled integration.

### Lane D

- Formal Gate-3 state remains `M1_CONTRACTED`; `M3_SYNTHETIC_READY = EVIDENCE_SUPPORTED` remains an observation only; promotion remains owner-ruling-pending.
- Historical accepted functional code remains `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`.
- Current-main FVS evidence supports one bounded local-real non-production chain: semantic retrieval remains non-binding, source-native PTS/timebase refinement is measured, human ACCEPT is `EDITORIAL_INFERENCE`, a REAL plan exists, a non-production preview was produced, verifier and TechnicalQC passed, authoritative receipt revalidation passed, source bytes remained unchanged, and production/export eligibility remained false.
- The human pre-plan ACCEPT is not mislabeled as editorial QC of the rendered preview.
- Repository authority does not attest preview screenshot bytes; `VISUALLY_OBSERVED` remains external-only where applicable, and `AUDIO_OBSERVED` remains absent.
- F-1...F-5 remain unresolved on the historical Gate-3 path after dependency-aware review. Later FVS mechanisms are analogous/better in places but do not retroactively repair the selected historical path.
- No phrase in D legitimately turns FVS PASS into Gate-3 promotion.

## Evidence limitations

- R2 performed repository/static review only. No fresh Lane-B or Lane-D portable runtime suite was executed because this review did not have an exact runnable checkout surface through the connector.
- Historical test/certification counts are treated as prior repository evidence, not fresh R2 measurements.
- Preview media bytes are not committed; R2 verifies the repository-attested digest/provenance records, not the external media bytes themselves.
- Protected/archive-media Gate-3 behavior, production/export, provider/model execution, visual QC and audio observation remain outside this review.

## Compact six-cycle review

1. **Factual/current accuracy — PASS.** Planning ref, current main, frozen lane heads and both controller refs were directly re-fetched.
2. **Consistency — PASS with one B template defect.** B's Gate-1 interpretation and D's Gate-3 interpretation of FVS are mutually compatible; R2-B-01 is an internal B taxonomy contradiction.
3. **Contract integrity — PASS after finding capture.** Hard Gate-0 dependency and Gate-promotion boundaries remain intact. R2-B-01 must be corrected before B is synthesis-ready.
4. **Falsifiability — PASS.** B leaves real metrics/uncertainty/coverage values preregistration-gated; D's residuals name observable closure conditions.
5. **Provenance/safety — PASS with R2-B-01 blocker.** No evidence strength was upgraded by R2; D preserves human/visual/audio distinctions.
6. **Handoff readiness — CONDITIONAL.** D is ready with findings. B requires one bounded correction and targeted re-review before F synthesis should consume it as accepted preparation.
