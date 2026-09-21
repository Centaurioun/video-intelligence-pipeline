# Gate-0 capability map

Primary executor classes are exclusive. A node that needs owner authorization and later Mac execution is
split into two nodes so each node has exactly one primary class.

| Node | Remaining/current work | Primary executor class | Lane status | Why |
|---|---|---|---|---|
| G0-A1 | Fresh current-state reconstruction | `CHATGPT_NATIVE` | **CHATGPT_COMPLETE** | Repository/ref reconciliation only |
| G0-A2 | Reproducibility-recovery lineage and supersession audit | `CHATGPT_NATIVE` | **CHATGPT_COMPLETE** | Static evidence/provenance reasoning |
| G0-A3 | Capability partition and owner/Mac separation | `CHATGPT_NATIVE` | **CHATGPT_COMPLETE** | Static authority analysis |
| G0-A4 | Frozen-plan PB-1..PB-12 remediation specification | `CHATGPT_NATIVE` | **CHATGPT_COMPLETE** as preparation packet | No new architecture; exact repair recipe is in `plan-remediation-packet.md` |
| G0-A5 | Produce next frozen full implementation-plan revision on the Gate-0 authority lineage and run clean plan review | `CHATGPT_NATIVE` | **PENDING downstream routing** | The 4,763-line controller-only plan/spec/ruling do not exist at this lane's mandated `BASE_MAIN`; this lane does not own `controller/gate0/portfolio-v1`. The preparation required to perform the revision is complete here; integration/routing must preserve one authoritative plan surface. |
| G0-P1 | Exact base-main pure-Python/schema/verifier test run in ChatGPT sandbox | `CHATGPT_PORTABLE_EXECUTABLE` | **NOT_OBSERVED** | Exact commit snapshot could not be filesystem-materialized; synthetic tool checks are not substituted for repo tests |
| G0-M1 | Reproduce verifier-derived signed-build entitlement extraction / CodeDirectory-CDHash/build-output evidence on the target Mac | `CODEX_MAC_LOCAL_REQUIRED` | **PENDING** | `codesign`, Mach-O signature structures, local signing identity and exact signed output are environment-specific |
| G0-M2 | Verify exact App Sandbox filesystem and network-denial behavior, including local/loopback/DNS/provider-shaped attempt classes required by the governing Stage-B contract | `CODEX_MAC_LOCAL_REQUIRED` | **PENDING** | macOS App Sandbox and its denial evidence cannot be substituted by Linux |
| G0-M3 | Verify exact local Stage-A runtime/model/tool/media-fixture prerequisites and paths without widening authority | `CODEX_MAC_LOCAL_REQUIRED` | **PENDING** | local model/runtime, signed bundle, tool paths and filesystem entitlements are machine-specific |
| G0-O1 | Approve the *future revised and cleanly reviewed* evidence-DAG implementation plan | `OWNER_REQUIRED` | **PENDING, NOT YET ACTIONABLE** | Current frozen plan is explicitly not ready for owner review |
| G0-O2 | Issue the future Generation-B runtime policy decision required by `CANONICAL_CONTRACTS.md` §5 | `OWNER_REQUIRED` | **PENDING, PRE-EXECUTION** | Design ruling is not a runtime ALLOW |
| G0-O3 | Explicitly authorize live Stage-B signed-probe execution | `OWNER_REQUIRED` | **PENDING, FUTURE** | Current task expressly forbids live Stage-B execution |
| G0-M4 | Execute the authorized live signed Generation-B/v3 probe and collect exact Mac evidence | `CODEX_MAC_LOCAL_REQUIRED` | **BLOCKED on G0-O1/G0-O2/G0-O3 and valid implementation** | Requires exact macOS signed runtime; no Linux equivalence |
| G0-O4 | Authorize any model download/change, dependency installation, entitlement/signing widening, or comparable authority expansion if later proven necessary | `OWNER_REQUIRED` | **CONDITIONAL** | No such authorization is inferred here |
| G0-O5 | Re-admit `OD-1(b)` if desired via a new owner ruling and new spec revision | `OWNER_REQUIRED` | **CONDITIONAL / NOT CURRENTLY NEEDED** | Current certified spec is deliberately `OD-1(a)`-only |
| G0-O6 | Gate-0 promotion | `OWNER_REQUIRED` | **BLOCKED / NOT REQUESTED** | Evidence is incomplete and promotion authority is separate |

## Mac-local load-bearing rationale

Mac-local is not a synonym for “Codex did it before.” The classified Mac nodes depend on evidence that
is inherently produced by the target macOS environment:

- Apple `codesign` parsing/extraction and the actual signed bundle's CodeDirectory/CDHash;
- App Sandbox enforcement and exact filesystem/socket/network denial behavior;
- target-machine signing/runtime/tool/model paths and sandbox read scopes;
- execution of the signed controller/worker pair under the actual sandbox;
- the exact live evidence package and its source identities.

A Linux reconstruction may validate pure algorithms, schemas, Git semantics, or deterministic fixtures,
but it cannot upgrade those Mac-specific facts.

## Current owner burden

There is **no actionable owner approval request in this lane today**. The current plan must first be revised
and cleanly reviewed. The owner gates above are explicit future dependencies, not invitations to approve
the current broken plan.
