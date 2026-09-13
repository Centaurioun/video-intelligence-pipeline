# Gate-2 M2_SCAFFOLDED receipt

**Design authority:** `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`
**`APPROVED_DESIGN_BLOB_SHA`:** `0fee9ae94c1640e665edd98ac11305838fd099ec`
**Erratum commit:** `a546e65b76a990e6e40d3f67619a8fa2e63bc855`
**`SHARED_CONTRACT_BLOB`:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

| Criterion | Derived evidence key |
| --- | --- |
| `M2-1` | `preregistration_validates` |
| `M2-2` | `placeholder_rejected` |
| `M2-3` | `fault_protocol_repeatable` |
| `M2-4` | `frozen_surface_unchanged` (content digest, Git-independent) |
| `M2-5` | `verifier_fails_closed` |
| `M2-6` | `no_mechanism_dependency` |
| `M2-7` | `local_only_zero_egress` |
| `M2-8` | `branch_closure_recorded` |
| `M2-9` | `metaguard_reachable` |

Maturity is computed by `gate2.evidence.collect_evidence` plus
`gate2.verify.evaluate_bundle`; nothing in this receipt asserts a value the code does not derive.
