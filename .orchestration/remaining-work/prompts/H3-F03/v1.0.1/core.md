# H3-F03 Frozen Core v1.0.1 — Current Contract Reconciliation

**Status:** independently reviewed `ACCEPT_WITH_LIMITS`; H0 registration is pending, so this successor is not active for execution. It preserves `h3-f03-core-v1.0.0` unchanged.

## Authority and scope

This core reconciles F03 to the current accepted Gate-2 implementation and F01 preregistration contract. The Owner's 2026-10-17 continuation authorizes bounded generated/synthetic F03 work only after exact launch admission, exclusive path ownership, security preflight, and a valid HEAVY_CPU lease. This core grants no signer/key provisioning, no cryptographic manifest operation, no protected-media/provider/model/GPU work, no production or Gate promotion, and no canonical-main integration.

Base for the proposed F03 candidate is H0 `75244d786aab82520590aa2e700a21bdf83c334f` (tree `b202c88b5002b0b9442a164bc6e0b62a5669ae1e`). Accepted dependencies are F01 `345f9526d54f4fbd582c15f4b0f613bc8ab3996e` (tree `daea7e43cfae051a56927daaf51da5e2a221759d`) and F02 `d8c42ba7c276e8df86991904efaf0dc09ed5fd01` (tree `720459d545f387688bd1eae1c9a5656d39b75aee`). F02 is a separate accepted immutable dependency; it is not an ancestor of H0. At the H0 base, F03's consumed F02 `workload.py` and `recovery.py` blobs equal the blobs at the accepted F02 candidate. The F02 `faults.py` blob differs and is not an F03 measurement dependency.

## Reconciled contract matrix

| v1.0.0 binding or requirement | Current immutable object / evidence | v1.0.1 disposition |
|---|---|---|
| `src/gate2/decision.py` blob `061d8b9bf2c32c3d7ba68cb7e70c6c99478a045e` | H0 `75244d7`: `83e2260d5c00f504169d6e377be6a842ad36af5a` | Replace binding. Retains BR-1..BR-9, C1..C7, measured-carrier rules, and `adoption=false`. |
| `src/gate2/verify.py` blob `a692e5036a8d5c75251b1c2416bbafda5ead2368` | H0 `75244d7`: `9fa4a0ef05c5495ed2b2a16fbfc1362a3e5e8e35` | Replace binding and reconcile input contract to accepted F01 preregistration v1. Verifier must validate exact closed payload, consumed fingerprints, freeze digest, and evidence/carrier identities; never infer validity from caller-provided flags. |
| `src/gate2/cli.py` blob `ce1004bca5a5912dc08abc29f2ea4609fda58d87` | H0 `75244d7`: `4e79a1b7ba662bd0eaa90b3cb602b6b6fdc06593` | Replace binding. CLI translates the decision engine's rows to the normalized disposition schema and fixes safety fields false. |
| `schemas/gate2/disposition.json` blob `c2052f28b8bd6e9e12eae0903269cc095d264e9e` | H0 `75244d7`: `b0d8781755d5e6b3ab9cd52852f44a9defcd51f4` | Replace binding. Contract output is the CLI-normalized closed object (`scope=synthetic/generated`; adopted/promotion/production flags false). |
| `experiments.py` blob `0a4e1f57274ea1b7575ac6e0b96327fd1e515a9c` | Retired from current H0 | Do not restore. Its T1..T9 experiment registry is historical design/oracle context. Current executable BR/C decisions live in `decision.py`; any required falsification coverage belongs in tests and frozen measurement definitions. No one-to-one runtime-equivalence claim is made. |
| `discrimination.py` blob `c78ad0b63693d73d22ed4faacf0858a8cfdc03d3` | Retired from current H0 | Do not restore. C1..C7 classes and mechanism mapping live in `decision.py`; positive/false-suggestion discrimination remains a required test oracle, not an assumed runtime module. |
| F03 preregistration input shape | F01 accepted `src/gate2/preregistration.py` `e416dc31ab171774e690f5f78df5444f7140a68d`, `measure.py` `c8d68e019d7b4340346f02162fd2e0cc8c7c936d`, schema v1 `559ca4ed8171cecbf3dc0023e955c9bacc4a0855`, measurement schema `8eaa06b4b314cc97db73cf6eb05aea7089cd3aba`, all at accepted F01 commit `345f9526...` and identical at H0 | Replace the old F03 verifier's `workload.repetitions` / `metrics.metric_id` assumptions. Consume F01's actual v1 payload (`fault_schedule.repetitions`, metric `name`, exact `contract_fingerprints`, and canonical `freeze_digest`) through the accepted F01 API/schema. Tests must reject unknown keys, stale/missing schema fingerprints, modified frozen bytes, and mismatched evidence bindings. |
| F02 generated workload/recovery | Accepted F02 `d8c42ba...`: workload `dcba4d5163f36a118a2095b198b4310b17f9899a`; recovery `a13fedb5776f08371fcf653157fccd27d130279d`; both equal H0 blobs | Bind the exact accepted F02 head in every preregistration, evidence row, and launch overlay. Use only generated workload and synthetic recovery. Do not substitute historical F02 `83bfb...`. |
| F02 fault injector | Accepted F02 blob `a5313492798ea7701f8335b7ae17799411da3049`; H0 base blob `77927bf1e243dce448585b4823db5c5aa672026e` | Not consumed by F03's workload/recovery measurement path. Do not claim the H0 blob is the accepted F02 injector or use it as a measurement dependency. |
| v1.1.5 schema-v2 / pre-observation-anchor design | `origin/antigravity/f03-v2-successor-reconciliation-20261015` at `a21b0bb2defcbc6db89058812e683089d51549d8`; design blob and two exact `ACCEPT_WITH_LIMITS` receipts are cited in the accompanying reconciliation record | Design-only. Do not activate schema-v2, require/use its signer, or claim authenticated timestamp/anti-replay. Preserve the reviewed proposal and receipts unchanged. Current F01 accepted v1 closed payload + freeze digest remains the operative prereg contract. Any future requirement for v2 or an owner-signed anchor blocks execution until separately authorized and provisioned. |

## Operative frozen measurement and evidence rules

1. Before observation, create a complete F01 schema-v1 payload with exact consumed fingerprints, resource request, dependency generations, workload/configuration identities, ordered fault schedule, metric definitions/units/repetitions/bounds, evidence declarations, and run/attempt identities. Validate and seal it using the accepted F01 `Preregistration.from_payload(...).seal()` contract. Freeze its exact canonical bytes and SHA-256 digest in a durable parent record before any measurement. The digest provides content integrity; it is not a signature or trusted timestamp.
   The F01 accepted core/overlay consumed-contract map is exactly: `gate2_synthetic_candidate=88bff2e1be00bf3717a48c00a3529cabce3d16b5`, `gate2_reconciliation=063ae16e9ae6122bd5a460e80a4b167aa0d60a4e`, `canonical_contracts=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, `resource_policy_v5=4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`, `gate2_protocol_candidate=04ea5cd54eada4ac0d0610f8f4628a7c871987b7`, `gate2_measure_candidate=07588fc7c721068b678f41023f7358b53c275c0b`, `gate2_preregistration_schema_candidate=3530190eabd6efccfae0cb090423c310c6e12c02`, and `gate2_measurement_schema_candidate=0bf2b12cd75a0d72e815e82089f180a7d5e04070`. Separately bind the F01-produced v1 preregistration and measurement schemas by their accepted candidate blobs `559ca4ed8171cecbf3dc0023e955c9bacc4a0855` and `8eaa06b4b314cc97db73cf6eb05aea7089cd3aba`; do not confuse F01's consumed schema fingerprints with its produced schema objects.
   For F03 metric definitions, map F01 `metrics[].name` to the evidence `metric_id`, retain `metrics[].unit`, use `numeric_bounds[name]` for the bound, and use `fault_schedule.repetitions` for required repetition coverage. This mapping is closed and deterministic.
2. The F03 verifier must validate the actual F01 v1 payload rather than a parallel legacy shape. It must recompute/compare the freeze digest; validate its closed field sets and exact consumed fingerprint map; bind F01/F02 heads, candidate, each metric carrier, repetition, unit, fault/workload/config digest, and decision digest; constrain every carrier to the evidence root; and reject historical Attempt-4 as a current carrier. The current verifier source does not yet establish all these predicates; they are explicit required RED/GREEN verification before any measurement, not an implied current pass.
3. Run bounded generated/synthetic workload only, using the exact accepted F01/F02 dependency identities and the active HEAVY_CPU lease. Freeze schedule, config, bounds, and repetitions before observation. Report only quantities with actual current carriers as `MEASURED`; missing carriers remain `NOT_OBSERVED` with no value or fabricated evidence class.
4. Preserve BR-1..BR-9 and C1..C7 fail-closed decisions, a reachable clean-negative branch, explicit false-suggestion discrimination tests, and `adoption=false` for every mechanism. A measured deficit can only make the smallest mapped mechanism eligible for a separately authorized later comparison.
5. Keep production eligibility, Gate promotion, infrastructure adoption, authentic-model claims, and real-media claims false. Attempt-4 remains historical reference context only.

## Exact source, schema, and policy bindings

The full immutable map is in `core.json` and `contract-reconciliation-20261017.json`. In addition to the matrix above, retain canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, resource-policy-v5 blob `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`, Gate-2 reconciliation blob `063ae16e9ae6122bd5a460e80a4b167aa0d60a4e`, and Attempt-4 reconciliation blob `279c585d62becee5d369077c063d634fe54524a5` as exact immutable references. The old `gate2_synthetic_candidate` commit `88bff2e1be00bf3717a48c00a3529cabce3d16b5` is historical design evidence, not the current F03 source base.

## Exclusive write domain and required verification

F03 candidate writers may modify only:

- `src/gate2/decision.py`
- `src/gate2/verify.py`
- `src/gate2/cli.py`
- `schemas/gate2/disposition.json`
- `tests/gate2/unit/test_decision.py`
- `tests/gate2/unit/test_verify.py`
- `tests/gate2/integration/test_cli.py`
- `tests/gate2/integration/test_scale_restart_decision.py`
- `.orchestration/remaining-work/runs/H3-F03/`

Controller-owned versioned prompt/index/Atlas/allocation/launch metadata stays exclusively with H0. Before source writes, verify no competing writer, exact base and branch, clean isolated F03 worktree, accepted dependency identities, reviewed overlay, preflight, and fresh resource leases. Test the current verifier contract with security-focused RED cases before repairing it. Run focused F03 tests, full `tests/gate2`, and the accepted F02 regression checks on their exact candidate. Obtain independent exact-candidate feature review before H0 admission.

## Non-goals and unresolved future requirements

No schema-v2 adoption, cryptographic preregistration signature, authenticated timestamp, or anti-replay guarantee is claimed by this v1 successor. No operation may fabricate or borrow an owner signing identity. If the task's accepted security contract is later determined to require the reviewed v1.1.5 schema-v2 or owner-signed pre-observation anchor, stop before source mutation or measurement and request separate owner authorization/key provisioning. No real benchmark, provider/model/remote service, protected media, GPU/MPS, infrastructure adoption, Gate promotion, or canonical-main change is permitted.
