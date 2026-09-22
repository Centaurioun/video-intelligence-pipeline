# Executor Classification Review — R3

## Rule

Executor class is determined by the truth condition of a node, not by historical executor.

Approved primary classes observed in F:

- `CHATGPT_NATIVE`
- `CHATGPT_PORTABLE_EXECUTABLE`
- `CODEX_MAC_LOCAL_REQUIRED`
- `OWNER_REQUIRED`

No fifth class is introduced.

## Gate 0

- Plan revision/review: `CHATGPT_NATIVE` — correct.
- Portable/static implementation: `CHATGPT_PORTABLE_EXECUTABLE` — capability classification is correct, but explicit implementation authorization is missing upstream; see R3-B01.
- Target-Mac signed-output/tool/runtime facts: `CODEX_MAC_LOCAL_REQUIRED` — correct where the truth depends on the target Mac.
- Actual App Sandbox denial behavior is Mac-local but is wrongly placed inside a pre-policy node; see R3-B02.
- Live signed Stage-B probe: `CODEX_MAC_LOCAL_REQUIRED` after exact runtime policy and live authorization — correct.

## Gate 1 provider arm

**FAIL — R3-B03.**

The corrected controlling Lane-B re-review says future provider execution is selected from the then-authorized provider-capable environment. It is not intrinsically Mac-local and is not preassigned to Codex.

That does **not** establish `CHATGPT_PORTABLE_EXECUTABLE`. The class definition requires ChatGPT to be able to execute the node in its portable environment. Future provider work may depend on credentials, connector availability, egress policy, retention policy, and provider-specific execution capability.

Bounded correction:

1. preserve the owner execution/provider/model/egress authorization gate;
2. after the preregistration and authorization exist, perform a `CHATGPT_NATIVE` capability/routing check;
3. use only one of the existing primary executor classes once factually supported;
4. do not default to Codex merely because ChatGPT lacks access;
5. keep the provider execution parked/unmaterialized if no authorized executor exists;
6. add an arm-completeness closure so every preregistered arm has its required artifacts or preregistered terminal failure before deterministic comparison verification.

## Gate 2

F's current real-measurement class is `CODEX_MAC_LOCAL_REQUIRED`.

The governing scientific dependency is exact accepted runtime/workload/sandbox identity. The Gate-2 design qualifies measurements by host and explicitly distinguishes Darwin/Linux units. DEP-9 requires a declared present digest-recorded runtime identity.

For the currently intended owner-local Mac realization, the class is reasonable. Because the executable real preregistration is still future/PARKED, wording should be conditional: retain `CODEX_MAC_LOCAL_REQUIRED` if the frozen study selects the owner Mac. If another exact accepted environment is authorized, reroute through the existing class system without weakening runtime identity, provenance, units, or workload binding.

This is R3-N01 and is non-blocking while parked.

R3-B04 is a separate dependency defect: real measurement lacks a fail-closed admission-repair closure.

## Gate 3

- F-1/F-2/F-3/F-5 bounded repairs after one reopening: `CHATGPT_PORTABLE_EXECUTABLE` — correct while frozen semantics are preserved.
- Portable certification: correct.
- F-4 timing: `CODEX_MAC_LOCAL_REQUIRED` — correct because static proof cannot close authoritative measured timing.
- Future real non-production protected/archive chain: local/Mac execution only after explicit owner scope — correct.
- Human editorial QC: `OWNER_REQUIRED` — correct.
- Production/export: separately `OWNER_REQUIRED` — correct.

## Cross-cutting

The stale workspace verifier and test-only FFmpeg executable-path seam are appropriate portable/TDD work. Linux FFmpeg observations remain Linux/version-qualified and do not replace exact Mac/Homebrew evidence.

## Result

`EXECUTOR_PARTITION_VALIDATION=FAIL`

Blocking: `R3-B03`.

Non-blocking qualification: `R3-N01`.
