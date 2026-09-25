# Root J Owner/Coordinator Review — Second Bounded Remediation Required

**Date:** 2026-09-25
**Reviewed remote head:** `5585fed27cc1343074bffb62005d9ffa011222ef`
**Last source/schema/test-changing commit:** `2e4a5d4225473dcb3a54272d497e4d56178dc6b9`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_J_SECOND_BOUNDED_REMEDIATION_REQUIRED
ROOT_J_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Verified clean facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-J remote head is exactly `5585fed27cc1343074bffb62005d9ffa011222ef`;
- the continuation from `44ac8ffe...` is remotely durable;
- every continuation write is inside Root-J's authorized product/schema/test/durable-state family;
- J-R2 schema/runtime coherence, J-R3 payload closure, J-R4 registry confinement, J-R5 synthetic-axis representability, J-R6 verifier state matrix and J-R7 verifier independence all have substantial fresh falsification evidence;
- the reported test counts remain Root-J local execution evidence; this coordinator did not rerun them.

## SHA bookkeeping correction

The handoff records:

`PRODUCT_TERMINAL_SHA=8132e000116a8471f3f14e6303948a99370415fc`

but that commit adds only post-repair lane memos.

The last source/schema/test-changing commit is:

`2e4a5d4225473dcb3a54272d497e4d56178dc6b9`

Therefore future handoffs must distinguish:

- `PRODUCT_TERMINAL_SHA=last source/schema/test-changing commit`;
- later verification-memo commits;
- final handoff/branch head.

This is bookkeeping, not a product blocker.

## Why Root J is not yet terminal

The master software-completion design says J is terminal only when the future benchmark framework is coherent, its synthetic/generated envelope is verified, and real-outcome/winner claims remain explicitly outside scope.

The historical approved Gate-1 plan additionally requires:

- an explicit declared candidate/query universe;
- a label/evaluation leakage firewall;
- downstream evaluation envelopes whose references are typed and resolvable;
- synthetic fixtures that assert no real provider/corpus/reviewer observation.

Two remaining IMPORTANT findings violate those requirements directly.

## J2-R1 — evaluation-envelope claim-class and reference binding

```
SOURCE=OPEN-ENVELOPE-CLAIM-1 / D1-D2
DISPOSITION=CONFIRMED_LOAD_BEARING_SOFTWARE_BLOCKER
```

A sealed SYNTHETIC run currently verifies even when `evaluation_envelope.json` carries:

- `provider_status=SUCCESS` or `ESCALATED`;
- reviewer/gold/judgment/adjudication references that are not bound to the run's synthetic claim class;
- typed references that need not resolve to artifacts/identities inside the closed run.

This can make a synthetic run structurally assert real-provider execution or real human/corpus provenance while `result.json` simultaneously carries the exact synthetic nonclaim.

### Required closure

The evaluation envelope must be bound to the run's claim class and closed artifact universe.

For `synthetic-v1`:

- provider execution status must not assert SUCCESS/PARTIAL/FAILED/ESCALATED as a real provider observation; absent/NOT_OBSERVED semantics must be represented fail-closed under the existing contract rather than by inventing a real invocation;
- evaluation-only refs may exist only when the current synthetic run shape actually declares and resolves the referenced synthetic artifact/identity;
- every typed ref in the envelope must resolve against the closed run's declared artifact/descriptor/query/unit identity universe;
- unresolved/foreign refs fail with a deterministic typed code;
- no synthetic envelope field may create a real provider/model/reviewer/corpus observation claim.

Do not remove legitimate downstream synthetic evaluation merely to make the test green.

## J2-R2 — preregistered frozen query universe

```
SOURCE=OPEN-QUERY-UNIVERSE-1 / D1-D3
DISPOSITION=CONFIRMED_LOAD_BEARING_SOFTWARE_BLOCKER
```

The verifier currently derives the query universe from `ranking_inputs.jsonl`, which is the artifact being checked. A consistently re-digested relabel/drop/subset can therefore redefine its own universe and still verify.

This violates the historical plan's explicit Task-7 requirement for a **declared candidate/query universe** and undermines deterministic ranking/recomputation.

### Architecture ruling

No new owner architecture choice is required.

The query universe is preregistration material and therefore belongs in the preregistered comparison contract.

Root J must add a closed frozen `query_ids` declaration to `comparison.json` / `ComparisonSpec` (or the exact semantically equivalent preregistration field if the current implementation already has a canonical name), and bind:

```
declared comparison query_ids
==
ranking_inputs query IDs
==
ranked_outputs query IDs
==
any evaluation-envelope query_refs
```

with exact identity/set/cardinality semantics appropriate to the frozen comparison.

The producer must emit it before ranking/evaluation.

The verifier must not derive the authority universe from the artifact it is validating.

If candidate-universe authority is discovered to suffer the same self-declaration defect during this repair, close it under the same preregistration principle rather than leaving an isomorphic hole.

## OPEN-CLAIM-PROSE-1 disposition

```
DISPOSITION=NOT_A_CURRENT_LOAD_BEARING_BLOCKER
ROUTE=N/O + CHAPTER-2 PROTOCOL/NAMING DISCIPLINE
```

The lane suggested scanning every string leaf for words such as winner/superiority/real-performance.

That remediation is NOT adopted as binding architecture.

Opaque IDs, version identifiers, protocol identifiers and model-request strings are data/identities; turning arbitrary identifiers into a natural-language censorship surface would be brittle and may reject legitimate future benchmark inputs.

The structural claim channels remain binding instead:

- exact synthetic mode/nonclaim;
- observed/resolved state rules;
- provider status;
- typed provenance refs;
- declared treatment and population;
- result/outcome state.

If a field is semantically claim-bearing, validate it structurally. Do not globally police prose in opaque identity fields.

The existing finding remains useful for O/Chapter-2 protocol design so that human-facing reports do not reinterpret arbitrary IDs as evidence claims.

## J-DELTA-2 / workspace source authorization

```
DISPOSITION=TRUE_SHARED_AUTHORITY_RESOLVER_DELTA
ROOT_J_BLOCKER=NO
ROUTE=ROOT_N_CONVERGENCE
```

The owner explicitly authorized `src/gate1/**` for Root J.

The current Root-H resolver nevertheless authorizes only paths historically observed by Root E, so the new mandated `src/gate1/schema_validator.py` is reported unauthorized.

This is the same shared-resolver family as Root-I `PROB-ROOT-I-001`.

Root J must not edit `scripts/verify-workspace.sh`.

N must reconcile the software-completion root/domain authority model so explicit current root write domains are represented without falling back to historical observed-path enumeration.

## Other residuals

The following may remain non-blocking unless the J2 repairs prove otherwise:

- exact future scientific/preregistered coverage rule;
- OPEN-CLAIM-PROSE-1 as above;
- TOCTOU defence-in-depth requiring an in-process concurrent attacker;
- latent validator-minor dialect issues not reachable through shipped schemas;
- independence-oracle coverage improvements when the shipped verifier itself remains independently clean;
- real benchmark/provider/model/winner work.

## Required fresh falsification

Fresh lanes that did not write the repair must attack at least:

1. SYNTHETIC envelope with `provider_status=SUCCESS/PARTIAL/FAILED/ESCALATED`;
2. foreign/dangling reviewer/gold/judgment/adjudication/capability/query/coverage/failure refs;
3. legitimate synthetic evaluation refs that should still pass;
4. q2->q9 consistent relabel in ranking input/output;
5. query drop/subset/addition;
6. comparison-declared query order/set mismatch;
7. candidate-universe isomorphic self-declaration attack if applicable;
8. prior J-R2..J-R7 regressions.

## Required terminal conditions

A new terminal claim is acceptable only when:

```
ROOT_J_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
EVALUATION_ENVELOPE_CLAIM_CLASS_BINDING=PASS
EVALUATION_ENVELOPE_REFERENCE_CLOSURE=PASS
PREREGISTERED_QUERY_UNIVERSE=PASS
RANKING_QUERY_UNIVERSE_BINDING=PASS
J_R2_SCHEMA_RUNTIME=PASS
J_R3_PAYLOAD_CLOSURE=PASS
J_R4_REGISTRY_CONFINEMENT=PASS
J_R5_SYNTHETIC_AXIS_REPRESENTABILITY=PASS
J_R6_STATE_MATRIX_ORACLE=PASS
J_R7_PRODUCER_INDEPENDENCE=PASS
REAL_BENCHMARK_RUN=NO
WINNER_DECLARED=NO
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
```

No merge to main is authorized.
