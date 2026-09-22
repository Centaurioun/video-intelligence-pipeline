# Revision-10 Successor — Specification Remediation Checkpoint B

**Run:** `run-20260922-gate0-rev10-successor-v1`  
**Checkpoint:** `B`  
**Role:** `G0_REV10_SUCCESSOR_AUTHOR`

Checkpoint B binds the fully remediated specification candidate blob:

`3a6a94d7d976cbef73bce4030f4b4b0a2941c10a`

at:

`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.

No implementation or implementation-plan file is changed.

## Closure represented

- **RR9-2-F01:** production N4a now has one verifier-owned measure-and-handoff boundary that constructs
  the opaque continuity capability directly from the measurement-operation return values. Tier-1 adds a
  TEST-ONLY per-invocation non-content sentinel measurement oracle. Exact sentinels must reach N4b;
  actual-byte recomputation must differ/fail; replay, forged capabilities, alternate scalar APIs and
  producer/build/runtime-adapter sourcing are rejected. The oracle is not Generation-B configuration,
  runtime policy, retained evidence, a primitive field/node/nonce/witness or event evidence.
- **RR9-2-F02:** the old P7→§10.3 B1-reference problem is eliminated with the successor model; §10.3 is
  now the actual `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` definition.
- **RR9-3-AD-01:** Revision 10 is `OD_1_B_ONLY` by design authority. Historical B1 remains historical
  evidence but is not a future Generation-B predicate. No runtime A/B selector, producer baseline choice
  or fallback to OD-1(a) exists.
- **RR9-3-NB-01:** P19 arm (d) now defines `commit_id=base_controller_commit`, deterministic
  `strict_ancestry`, exact `commit_id:repository_path` bytes/blob, and P17 Mode-A digest semantics.
  P19 remains four classes and P20 two modes.

## Replacement security baseline

The successor freezes
`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.

Expected policy is independently derived from exact frozen S1, the exact verifier-owned canonical-role
mapping and frozen renderer/schema semantics. It is not sourced from S2, S8, the signed bundle, producer
metadata, build metadata, runtime-adapter metadata or caller-provided expected plist.

Observed signed S8 must close both exact keys and exact path values. Extra/missing paths, broader
ancestors, arbitrary alternate in-root descendants, aliases, outside-root/personal paths and
wildcard-equivalent widening fail.

## Exact canonical role mapping

The generation root remains:

`/private/tmp/vip-gate0/<generation_identity>/root`.

The specification now assigns one exact path to all fixed S1 roles plus deterministic consumed-order
indexed paths for both dependency-root families. P3b explicitly binds the exact canonical
`roots.output` role to S3's declaration/provenance law.

## Mechanical shape after remediation

Fresh candidate scans:

| Quantity | Result |
|---|---:|
| nodes | 12 |
| stages | 9 |
| sub-stages | 5 |
| edges | 28 |
| non-edges | 3 |
| predicates | 29 |
| failure codes | 29 |
| Tier-1 rows | 21 |
| verification checks | 21 |
| load-bearing table-directory rows | 8 |

Predicate→failure-code closure is one-to-one with no missing/orphan/many-to-one mapping. Every predicate
id is covered by the Tier-1 table. The obsolete live failure codes
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` and `BASELINE_ANCHOR_NOT_APPLIED` have zero occurrences.

Historical B1 remains present only in historical/supersession/prohibition contexts.

## Boundary state

This checkpoint performed static repository/specification work only. No build/sign, Generation B, live
Stage B, provider/model activity, protected/archive-media processing, runtime policy approval or Gate
promotion occurred.
