# Gate-2 M2_SCAFFOLDED receipt

**`CERTIFIED_CANDIDATE_SHA`:** `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
**Design authority:** `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`
**`APPROVED_DESIGN_BLOB_SHA`:** `0fee9ae94c1640e665edd98ac11305838fd099ec`
**Erratum commit:** `a546e65b76a990e6e40d3f67619a8fa2e63bc855`
**`SHARED_CONTRACT_BLOB`:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (content sha256 `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa`)
**`GATE0_SURFACE_AGGREGATE_SHA256`:** `a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af`

Maturity is computed by `gate2.evidence.collect_evidence` and
`gate2.verify.evaluate_bundle`; nothing here asserts a value the code does not derive.

| Criterion | Derived evidence key | What actually decides it |
| --- | --- | --- |
| `M2-1` | `preregistration_validates` | a freshly sealed document validates against `schemas/gate2/preregistration.json` |
| `M2-2` | `placeholder_rejected` | a placeholder `hypothesis_id` is rejected by the placeholder rule |
| `M2-3` | `fault_protocol_repeatable` | every harnessed fault class injects identically twice, and the representative-payload set equals `HARNESSED` |
| `M2-4` | `frozen_surface_unchanged` | the contract content digest and the Gate-0 surface aggregate digest both recompute from **committed** bytes (bytecode excluded) |
| `M2-5` | `verifier_fails_closed` | an empty evidence bundle yields `M1_CONTRACTED` with neither `M2` nor `M3` passed |
| `M2-6` | `no_mechanism_dependency` | the lock files contain no mechanism dependency |
| `M2-7` | `local_only_zero_egress` | the **whole Gate-2 artifact scope** has no network-import and no media-access surface, and `config/gate2/egress-attestation.json` declares zero counters and matches the audited scope |
| `M2-8` | `branch_closure_recorded` | all 13 fault classes are registered **and** every one of the nine mechanisms is joined to the experiment oracle that closes its branch (a blank oracle or incomplete map fails closed) |
| `M2-9` | `metaguard_reachable` | the meta-guard accepts the **sealed protocol's own** declared bounds (a protocol with no bound fails closed) **and** the independent certifier's written confirmation exists |

`M2-9`'s independent confirmation is `docs/gates/gate2/receipts/metaguard-certifier-confirmation.md`
(verdict `SIGNED`), which pins `metaguard.py` `3e199755…`, `decision.py` `061d8b9b…`,
`evidence.py` `d1df4428…`, `protocol.py` `04ea5cd5…` and `runner.py` `80422d59…`; those are the
blobs of `CERTIFIED_CANDIDATE_SHA`.
