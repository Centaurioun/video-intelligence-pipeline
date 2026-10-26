# H3-A04 Fixed-Leaf / Primitive-Producer Owner Decision Instrument

**Version:** `h3-a04-owner-decision-instrument.v1.0.0`
**Status:** `DECISION_REQUIRED — PROPOSAL_NOT_ADOPTED — IMPLEMENTATION_NOT_AUTHORIZED`
**Problem:** `H3-A04-LEAF-CONTRACT-01`
**Live base:** `eb3478d18d6aecced486f492b6962ab8a4e7e2c9` / tree `8bb47cdc53167f73345a78e0221ba75a0995fdae`

This compact instrument presents the remaining contract-owner choice. It does not amend the Frozen Core, adopt an interpretation, create source/test write authority, or authorize build/sign/codesign or live Stage-B activity.

## Exact evidence references

| Artifact | Immutable identity | Current observation |
|---|---|---|
| H3-A04 Frozen Core | live-main blob `e8d9627ca904df95c0f92f901bd7af7ae1a81e0e` | Says fixed measurement leaf is sole primitive producer and runs once. |
| Boundary implementation | `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`, blob `309fa7436d61ff3c48cd6f078a452fa8577bb82ce` | Calls signer observation helper once, validates it, creates one primitive inline, then forwards that same primitive. |
| Signer observation leaf | `src/gate0/feasibility/macos_stage_b_evidence_s8.py`, blob `fd2f08de9ffaa5cd38cd6f078a452fa85709b1e2` | `_run_codesign_entitlements(application) -> subprocess.CompletedProcess[bytes]`; returns `subprocess.run(...)` result. |
| Focused boundary tests | `tests/gate0/unit/test_evidence_boundary.py`, blob `9113a6ee14cb7f2a8b3235da74f86dee71690649` | Assert one helper call and primitive/handoff aliases; they do not prove `CompletedProcess` is the primitive. No tests were rerun in Lane C. |
| Successor spec | historical blob `d3d7a4611e375317e651049bceb345fe0d879744` | Exists in local object database but is not in/reachable from live-main tree; current-main wording is `NOT_OBSERVED`. |
| Task-6 plan | historical blob `5770a349b2b052e201d9c49b78092cb41bb38d39` | Exists locally, not in/reachable from live main. |
| Task-4 amendment | historical blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96` | Exists locally, not in/reachable from live main. |
| Prior independent proposal | `.orchestration/remaining-work/runs/controller-wave-20261027/a04-prior-owner-ruling-proposal-preserved-20261027.md`, SHA-256 `51c15611ef76cf1976cdf0b16e3217b8ea12813ba40990243de003d378659198` | Exact byte-preserving copy of the original local artifact at `/Users/yusuf/.codex/worktrees/ced2/video-intelligence-pipeline/.orchestration/remaining-work/runs/H3-A04/leaf-producer-contract-ruling-proposal-20261027.md`; original proposal base `02b7bb3b80aff301b657733155780b934fa70fba`, uncommitted/untracked there. `h3-a04-leaf-producer-ruling-proposal.v1.0.0`; status `PROPOSED_OWNER_RULING — NOT_ADOPTED — IMPLEMENTATION_NOT_AUTHORIZED`. Lane C independently reconfirmed current source/core/test blobs at the newer live base. |

## Owner choice

**Option B — recommended minimal contract-compatible clarification:** define `_run_codesign_entitlements(application)` as the single one-shot signer-observation subleaf, returning its successful `CompletedProcess[bytes]`. The existing boundary validates return code and byte stdout, derives the primitive exactly once from accepted S1 and signer stdout observations, then forwards that exact object. This matches observed code and Task-6 ordering but requires an explicit Frozen Core wording amendment because the current literal phrase assigns primitive production to the fixed leaf.

**Option A — literal primitive-return leaf:** specify a named fixed callable that accepts enough verified S1 input and the signer observation to return `N4ABoundaryPrimitive`, with an exact signature, input/output types, failure semantics and same-flow binding. The current `_run_codesign_entitlements(application)` does not provide renderer digest/length and returns `CompletedProcess[bytes]`; this contract cannot be inferred from the current source. Choosing A requires a larger contract delta and separately authorized implementation design.

Owner ruling: `UNDECIDED` (no adoption evidence identified on live main). The selected option must be recorded in a new versioned governing contract; until then H3-A04 remains parked.

## Proposed v1.0.1 wording if Owner selects B

> For `measure_and_handoff_n4a`, `_run_codesign_entitlements(application)` is the single fixed signer-observation subleaf and MUST be invoked exactly once. It returns the successful `subprocess.CompletedProcess[bytes]` produced by the signer observation command; it does not return `N4ABoundaryPrimitive`. The boundary validates success and byte-valued stdout, then constructs exactly one five-field `N4ABoundaryPrimitive` from the accepted S1 renderer bytes and that exact signer stdout. The resulting primitive object is registered and forwarded unchanged through Task-4 input, Task-5 projection, `N4ASealHandoff.measured_primitive`, and `N4AProductionResult.primitive`. “Fixed measurement-and-primitive-production flow” names the single in-boundary sequence; “observation subleaf” names the signer helper. No second constructor, alternate measurement route, retry, compatibility shim, optional/default handoff or fabricated measurement is permitted.

This text is a proposal. Do not edit Frozen Core v1.0 or publish it as adopted without the Owner's explicit selection.

## Common invariants and later acceptance predicates

Primitive fields remain exactly: `format`, `renderer_input_sha256`, `renderer_input_octets`, `signer_entitlements_sha256`, `signer_entitlements_octets`. Renderer values derive from exact accepted S1 bytes; signer values derive from the exact successful byte observation. One primitive instance must pass identity checks (`is`) through registration, Task-4, Task-5, handoff and result. Preserve `result.seal_capability is handoff.capability`, `result.transient_application is handoff.source_application`, exact handoff/registration identity, lifecycle binding, Task-3 write-free capture/refusal/cleanup, and Task-4 source/primitive identity preservation.

After contract adoption and separate exact implementation authority, behavioral RED/GREEN acceptance must verify: (1) exact callable/signature/types; (2) one observation invocation with no retry/alternate path; (3) independent synthetic byte digest and length derivation for the five fields; (4) exactly one constructor and rejection of secondary constructors/shims; (5) same primitive object across every consumer; (6) exact source/application/capability aliases; (7) existing Task-3 capture/refusal/cleanup regressions; (8) same-flow source/primitive pairing and fail-closed mismatch; (9) unchanged result field contract. RED must be a behavioral failure, never import/collection/environment failure. No real signing or native execution is authorized by this instrument.

## Decision boundary

The exact reconsideration point is receipt of an explicit Owner choice plus a versioned adopted contract with synchronized hashes. Even then, implementation requires a separate scoped Task-6 execution grant. No source change, test change, build, signing, codesign, live Stage-B work or Gate promotion follows automatically. Recommendation B remains distinct from adoption.
