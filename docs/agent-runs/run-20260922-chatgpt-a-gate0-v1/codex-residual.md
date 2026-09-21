# Gate-0 Codex/Mac-local residual

All nodes below are downstream residuals. This document authorizes none of them.

## M1 — signed-build identity / verifier-derived entitlement evidence

Required evidence eventually includes the actual target-Mac signed build output and verifier-derived
`codesign`/signature evidence required by the certified evidence-DAG design. Linux cannot create an
equivalent claim about the target signed bundle, CodeDirectory/CDHash, local signing identity, or actual
entitlement extraction.

Primary executor: `CODEX_MAC_LOCAL_REQUIRED`.

Preconditions:
- revised implementation plan is cleanly reviewed and owner-approved;
- implementation exists and passes its portable/static tests;
- any required signing/runtime authority remains within explicit owner scope.

## M2 — App Sandbox filesystem/network denial

The Stage-B question requires actual macOS App Sandbox behavior and attributable denial evidence across
the governed attempt classes. Exact host/loopback/DNS/provider-shaped behavior is a property of the
target Mac sandbox and signed process, not a Linux approximation.

Primary executor: `CODEX_MAC_LOCAL_REQUIRED`.

No live probe is authorized in this ChatGPT-A turn.

## M3 — exact local Stage-A runtime prerequisites

Before any live signed Generation-B/v3 execution, Codex must verify the exact local model/runtime,
synthetic input/tool paths, executable identities, and sandbox-readable dependencies required by the
governing plan. Historical evidence showed that absent weights/runtime inputs and filesystem/tool access
could block the live path.

Primary executor: `CODEX_MAC_LOCAL_REQUIRED`.

This node may not download a model, install dependencies, widen entitlements, or change signing policy
unless a separate current owner authorization explicitly permits the needed action.

## M4 — live signed probe and evidence collection

After all upstream plan/implementation and owner gates close, Codex is the appropriate executor for the
actual signed Mac probe and evidence capture.

Primary executor: `CODEX_MAC_LOCAL_REQUIRED`.

Hard prerequisites:
1. future revised plan owner approval;
2. implementation verification;
3. future Generation-B runtime policy decision;
4. explicit live Stage-B probe authorization;
5. exact local prerequisites verified without unauthorized widening.

Expected result remains evidence, not automatic Gate promotion. C12 stays `NOT_OBSERVED` until the
governing live evidence actually exists and passes its verifier.

## Not Codex residuals

The following are not pushed to Codex merely because Codex could do them:
- state reconciliation;
- lineage audit;
- plan blocker analysis;
- plan-remediation specification;
- ordinary pure-Python/schema/verifier tests when an exact portable snapshot is available.

Those are ChatGPT-native/portable work. Exact snapshot execution was unavailable in this lane and is
recorded honestly rather than reassigned to Mac by convenience.
