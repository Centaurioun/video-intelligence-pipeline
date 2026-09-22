# Accepted Content Map

Classification vocabulary is the synthesis contract. ACCEPT_FOR_LATER_INTEGRATION means the artifact may later be copied deliberately with exact provenance after F cold review and owner approval; it does not grant the artifact governing authority. ACCEPT_AS_EVIDENCE_ONLY means retain/use for reasoning but do not promote it as an operative contract.

## Lane A — chatgpt/gate0-prep-v1@2833c24364db1b4a57db7d80fa7db47037e36e0f

| Path | Classification | Semantic role / reason |
| --- | --- | --- |
| docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/current-state.md | ACCEPT_FOR_LATER_INTEGRATION | Reviewed current-state evidence; explicitly detects stale main handoff. |
| .../reproducibility-recovery-audit.md | ACCEPT_FOR_LATER_INTEGRATION | Durable historical/current lineage evidence. |
| .../capability-map.md | ACCEPT_FOR_LATER_INTEGRATION | Reviewed executor partition. |
| .../plan-remediation-packet.md | ACCEPT_FOR_LATER_INTEGRATION | Preparation evidence only; must never substitute for the authoritative revised full plan. |
| .../portable-verification.md | ACCEPT_FOR_LATER_INTEGRATION | Honest NOT_OBSERVED exact-repo execution plus narrow synthetic Git observations. |
| .../codex-residual.md | ACCEPT_FOR_LATER_INTEGRATION | Mac-only rationale and downstream boundaries. |
| .../owner-decisions.md | ACCEPT_FOR_LATER_INTEGRATION | Future owner gates; no current Gate-0 ask. |
| .../summary.md | ACCEPT_FOR_LATER_INTEGRATION | Reviewed lane summary. |

## Lane B — chatgpt/gate1-prep-v1@4e1ab18cde0398f1c390b203005e0a67905d7329

| Path | Classification | Semantic role / reason |
| --- | --- | --- |
| docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/manifest.md | ACCEPT_FOR_LATER_INTEGRATION | Exact lane identities. |
| .../current-state.md | ACCEPT_FOR_LATER_INTEGRATION | Reviewed Gate-1 parked state and FVS boundary. |
| .../benchmark-readiness-audit.md | ACCEPT_FOR_LATER_INTEGRATION | Neutral real-benchmark readiness surface. |
| .../metric-contract.md | ACCEPT_FOR_LATER_INTEGRATION | Preparation contract; no real metric is frozen. |
| .../evidence-templates.md | ACCEPT_FOR_LATER_INTEGRATION | Corrected taxonomy: NOT_OBSERVED is state, not evidence class. |
| .../node-register.md | ACCEPT_FOR_LATER_INTEGRATION | Corrected capability split. |
| .../portable-verification.md | ACCEPT_FOR_LATER_INTEGRATION | Exact runtime remains NOT_OBSERVED. |
| .../codex-residual.md | ACCEPT_FOR_LATER_INTEGRATION | Correctly narrowed Mac residual. |
| .../owner-decisions.md | ACCEPT_FOR_LATER_INTEGRATION | Future owner gates only. |
| .../summary.md | ACCEPT_FOR_LATER_INTEGRATION | Corrected reviewed summary. |

## Lane C — chatgpt/gate2-prep-v1@aeb35c442568da70372c12ccff66d3b30e07cd16

| Path | Classification | Semantic role / reason |
| --- | --- | --- |
| docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/current-state.md | ACCEPT_FOR_LATER_INTEGRATION | Preserve M3, deficit NOT_OBSERVED, mechanism NONE, and DEP-4 mismatch. |
| .../measurement-contract-audit.md | ACCEPT_FOR_LATER_INTEGRATION | Preserve C-N2 real-admission findings without invalidating synthetic M3. |
| .../real-workload-preregistration-candidate.md | ACCEPT_FOR_LATER_INTEGRATION | Non-executable candidate; retains clean-negative design and no invented thresholds/workload. |
| .../portable-verification.md | ACCEPT_FOR_LATER_INTEGRATION | Exact candidate runtime NOT_OBSERVED. |
| .../codex-residual.md | ACCEPT_FOR_LATER_INTEGRATION | Future real-study split; synthesis further splits deterministic disposition replay from Mac measurement. |
| .../owner-decisions.md | ACCEPT_FOR_LATER_INTEGRATION | No current infrastructure/real-run authority. |
| .../summary.md | ACCEPT_FOR_LATER_INTEGRATION | Reviewed summary with C-N1/C-N2 preserved. |

## Lane D — chatgpt/gate3-prep-v1@42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8

| Path | Classification | Semantic role / reason |
| --- | --- | --- |
| docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/current-state.md | ACCEPT_FOR_LATER_INTEGRATION | Gate-3/FVS authority reconstruction; consume with R2-D-01 dependency-delta correction. |
| .../fvs-gate3-crosswalk.md | ACCEPT_FOR_LATER_INTEGRATION | Assertion-level bounded FVS mapping; no promotion. |
| .../residual-reassessment.md | ACCEPT_FOR_LATER_INTEGRATION | F-1..F-5 remain open; consume with R2 dependency-aware proof. |
| .../portable-verification.md | ACCEPT_FOR_LATER_INTEGRATION | Fresh exact runtime NOT_OBSERVED. |
| .../codex-residual.md | ACCEPT_FOR_LATER_INTEGRATION | Owner reopening and Mac residual map; synthesize using R2-D-03 refinement. |
| .../owner-decisions.md | ACCEPT_FOR_LATER_INTEGRATION | Future Gate-3 owner boundaries. |
| .../summary.md | ACCEPT_FOR_LATER_INTEGRATION | Reviewed preparation summary. |
| dedicated manifest.md | PARK | File does not exist. R2-D-02 says identities are reconstructable; do not fabricate a historical manifest in F. |

## Lane E — chatgpt/cross-cutting-portable-v1@1e46352bc12cafd5745f48268e711d44b12171d1

| Path | Classification | Semantic role / reason |
| --- | --- | --- |
| docs/agent-runs/run-20260922-chatgpt-e-portable-v1/environment.md | ACCEPT_FOR_LATER_INTEGRATION | Exact Linux/tool/archive identities. |
| .../test-surface-map.md | ACCEPT_FOR_LATER_INTEGRATION | Portable-vs-Mac classification. |
| .../test-results.md | ACCEPT_FOR_LATER_INTEGRATION | Linux bounded measurement summary; repository pytest remains NOT_OBSERVED. |
| .../ffmpeg-portable-provenance.md | ACCEPT_FOR_LATER_INTEGRATION | Corrected durable BOUNDED_REPLAY supporting only FFMPEG_VERSION_SENSITIVE. |
| .../candidate-improvements.md | ACCEPT_FOR_LATER_INTEGRATION | Candidate/rejected options as design evidence; not implementation authority. |
| .../mac-verification-bundle-v1.md | ACCEPT_FOR_LATER_INTEGRATION | Corrected privacy-minimal future Mac evidence bundle. |
| .../codex-residual.md | ACCEPT_FOR_LATER_INTEGRATION | True Mac residual and portable residual split. |
| .../summary.md | ACCEPT_FOR_LATER_INTEGRATION | Corrected reviewed summary. |

## Candidate improvements within accepted evidence

| Candidate | Source | Classification | Reason |
| --- | --- | --- | --- |
| Test-only explicit FFmpeg/ffprobe executable-path injection | Lane E candidate-improvements.md | PARK | Worthwhile ChatGPT portability Goal after reviewed-graph approval; not yet implemented. |
| Reconcile stale workspace verifier source guard | Lane E candidate-improvements.md + current main verifier | PARK | Worthwhile ChatGPT TDD Goal; do not delete guard. |
| Generalized multi-platform production tool abstraction | Lane E candidate-improvements.md | REJECT | New abstraction/interface without measured need. |
| Real-tool generated probe/verifier coverage using explicit tool identity | Lane E false-GREEN audit | PARK | Can join portability work when exact snapshot is runnable; mocks remain logic-only evidence. |

No lane product/runtime code is accepted for mechanical integration by this synthesis. Whole-lane merges are not authorized.
