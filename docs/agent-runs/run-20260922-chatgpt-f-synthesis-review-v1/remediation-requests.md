# Bounded Remediation Requests — R3

These requests correct synthesis F only. They do **not** authorize product implementation, provider execution, Gate runtime work, protected-media work, promotion, or canonical-main mutation.

## RR-R3-B01 — explicit Gate-0 implementation authorization

Subject: `G0-O01`, `G0-P01`, and any dependent implementation-turn local-validation nodes.

Required correction:

1. Preserve `G0-O01` as owner approval/revision of the exact cleanly reviewed plan.
2. Add a distinct `OWNER_REQUIRED` implementation-authorization node after plan approval, or record plan approval and implementation authorization as two explicitly separate owner decisions in one owner interaction. Do not infer the second from the first.
3. Make `G0-P01` depend on explicit implementation authorization.
4. Make any implementation-turn build/sign validation depend on the same authorization.
5. Do not collapse `G0-O02` runtime policy or `G0-O03` live-probe authorization into implementation authorization.

No architecture change is required.

## RR-R3-B02 — split Gate-0 static/local preflight from runtime denial evidence

Subject: `G0-M01`, `G0-O02`, `G0-O03`, `G0-M02`, critical-path prose, and `CX-G0-MAC-PREFLIGHT`.

Required correction:

1. Split non-executing/static/local prerequisite checks from actual Stage-B/App-Sandbox denial observations.
2. Pre-policy Mac preflight may include read-only tool/runtime identities and other non-generation facts.
3. Signed-build/codesign identity may run only inside the exact separately authorized implementation/build-sign envelope.
4. Actual App Sandbox filesystem/network denial observations must not run before the required Generation-B runtime policy and exact live-execution authorization.
5. Move those denial observations into `G0-M02` or another post-policy/post-live-authorization Mac node.
6. Make node dependencies and prose critical path agree.
7. Preserve privacy-reduced evidence rules and `NOT_OBSERVED` when an observation has not run.

No live probe is authorized by this remediation.

## RR-R3-B03 — defer Gate-1 provider executor selection and add arm closure

Subject: `G1-P01`, `G1-P02`, `G1-N03`, and provider-arm routing.

Required correction:

1. Remove the unconditional `CHATGPT_PORTABLE_EXECUTABLE` claim from the future provider-execution node.
2. Preserve `G1-O02` as explicit owner execution/provider/model/egress authority.
3. After frozen preregistration and authorization exist, perform a `CHATGPT_NATIVE` capability/routing check over the actually available authorized provider-capable environment.
4. Instantiate/use only an existing primary executor class that is factually supported at that time. Do not invent a fifth class and do not default to Codex/Mac merely because ChatGPT lacks provider access.
5. Add machine-checkable arm-completeness closure between execution and `G1-P02`. Every arm named by the preregistration must have either required output artifacts or its preregistered terminal failure/coverage record before comparison verification.
6. Make `G1-N03` consume the same closure.

No provider call is authorized by this remediation.

## RR-R3-B04 — close Gate-2 real admission before measurement

Subject: `G2-N03`, `G2-O02`, `G2-P01`, `G2-M01`.

Required correction:

1. Add one fail-closed admission-closure node/result after `G2-N03`.
2. Allowed closure outcomes:
   - `NO_FIX_REQUIRED`, supported by the exact assessed frozen protocol;
   - `BOUNDED_FIX_REQUIRED_AND_VERIFIED`, after authorized `G2-P01` TDD implementation;
   - `ARCHITECTURE_WIDENING_REQUIRED`, which blocks measurement until `G2-O02` plus the approved design/plan/implementation/review chain closes.
3. Make `G2-M01` depend on that admission closure rather than treating assessment completion as sufficient.
4. Preserve C-N2 as future real-admission findings; do not reinterpret them as synthetic-M3 failures.
5. Keep infrastructure adoption and Gate promotion separately gated.

No real workload execution is authorized by this remediation.

## RR-R3-N01 — qualify Gate-2 Mac routing

Subject: `G2-M01` and `CX-G2-REAL-RELIABILITY`.

Required correction:

State that the load-bearing requirement is the exact frozen runtime/workload/sandbox identity. Retain `CODEX_MAC_LOCAL_REQUIRED` if the executable preregistration selects the owner Mac/local environment. If a different exact environment is later authorized, reconsider routing without weakening identity, provenance, measurement units, or workload binding.

This is non-blocking while `G2-M01` remains PARKED.

## No-remediation rulings

No correction requested for:

- CTR-02 substantive DEP-4 dependency semantics;
- Gate-specific FVS scope separation;
- historical B/E supersession;
- Gate-3 `container.py` provenance nuance;
- workspace-verifier diagnosis itself;
- Linux/macOS FFmpeg evidence separation;
- Gate-1's requirement for a terminal validity-bearing Gate-0 receipt rather than promotion;
- `NW-G0-PLAN` scope;
- `NW-X-PORTABILITY` bounded test-only seam;
- Gate-3 one-reopening residual strategy;
- path-selective integration followed by independent state reconciliation.
