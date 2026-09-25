# E1 envelope claim class + closure
BASE_SHA=288ecaa90768832ffe2b05983b5be75b08937a67
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=4
ATTEMPTS_TOTAL=448 REFUSED_TYPED=220 ACCEPTED=187 RAW_EXCEPTIONS=3
## PROVIDER_STATUS
Guard under test: `src/gate1/verify.py:730-744` (`_verify_envelope_claim_class`), called
from `verify_run` at `src/gate1/verify.py:812`, i.e. **after** `validate_envelope`
(`:811`) and **before** the frozen population is known.

Method: real roots built with `gate1.control.run_synthetic(spec, root)`; envelope rewritten
with `canonical_json_bytes`; `artifact_manifest.json` entry digest recomputed; `verify_run`
re-run. Divergences from the negative probes are therefore semantic, never digest-shaped.

| attempt | observed | note |
| --- | --- | --- |
| `provider_status=SUCCESS` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` | intended |
| `provider_status=PARTIAL` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` | intended |
| `provider_status=FAILED` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` | intended |
| `provider_status=ESCALATED` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` | intended |
| `provider_status=UNSUPPORTED` | ACCEPTED | intended fail-closed representation |
| `provider_status=deleted` (field absent) | ACCEPTED | `envelope.get` returns `None`; omission asserts nothing -> fail-closed, not a defect |
| `provider_status="OBSERVED"` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | descriptor-only status; not an envelope enum member |
| `provider_status="NOT_OBSERVED"` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | valid for a *descriptor*, not for the envelope |
| `provider_status="REQUESTED"` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | same |
| `provider_status="success"` / `" SUCCESS "` / `""` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | no case/whitespace folding |
| `provider_status=None` / `1` / `true` / `["SUCCESS"]` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | non-string refused before the guard |
| duplicate JSON key `"provider_status"` (`UNSUPPORTED` then `SUCCESS`) | REFUSED `NON_CANONICAL_ARTIFACT_BYTES` | `canonical_json_loads` rejects duplicate keys; first/last-wins smuggling is closed |
| `str` subclass whose value is `SUCCESS` (direct guard call) | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` | order-independent membership holds |
| `str` subclass overriding `__eq__`/`__ne__` (direct guard call) | **ACCEPTED** | `str.__hash__` is inherited, so the hash bucket matches but the equality probe fails -> guard misses. Not reachable through `verify_run`: a JSON round trip always yields a plain `str` |
| `frozenset({"SUCCESS"})` (direct guard call) | **ACCEPTED** | compares unequal to every member; unreachable through JSON |
| `provider_status=["SUCCESS"]` / `{"provider_status":"SUCCESS"}` (direct guard call) | RAW `TypeError` | unhashable value inside the `in` test; fail-closed but not typed (see D4) |
| `stage_status=SUCCEEDED` / `PARTIAL` / `FAILED` / `RUNNING` / `CANCELLED` / `BLOCKED` / `PLANNED` | **ACCEPTED** | every stage status is admitted while the run is synthetic (see D3) |
| `stage_status="REAL_SUCCESS"` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | enum enforced by the schema |
| `provider_status=SUCCESS` in `capability_descriptors.jsonl[0]` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | descriptor schema allows only `NOT_OBSERVED|REQUESTED|OBSERVED` |
| `resolved_model` + `model_status=OBSERVED` in a descriptor row | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` | `validate_descriptor` synthetic branch (`descriptors.py:136-148`) |
| `provider_status=SUCCESS` in `result.json` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | `additionalProperties:false` |
| `stage_status=SUCCEEDED` in `result.json` | REFUSED `INVALID_ARTIFACT_PAYLOAD` | `additionalProperties:false` |

Guard algebra conclusion: the guard is **dimension-local and sound for the
`provider_status` dimension only**. A direct call with a 24-field claim-bearing envelope and
no `provider_status` is ACCEPTED; with `provider_status=UNSUPPORTED` it is also ACCEPTED.
The guard inspects no field other than `provider_status`.

## REFERENCE_CLOSURE_MATRIX
Expected-tag table: `src/gate1/verify.py:757-775`; loop: `:776-790`. Authority sets come
from `_declared_universe` (`:566-636`): `universe["descriptors"]` = `capability_id`s,
`universe["queries"]` = `comparison.json query_ids`, `artifact_ids` = `spec.artifact_id` for
every shipped registry spec (**bare ids**, e.g. `ranked_outputs`; path strings with a suffix
are correctly refused), `unit_ids` = frozen population, `universe["source_occurrences"]` /
`["source_revisions"]` / `["splits"]` = `source_split.json` members.

"foreign refused" = both a foreign name and a dangling-but-well-tagged name were refused.
"in-run accepted" = the run's own declared identity was accepted.

| field | expected tag | foreign refused | in-run accepted | notes |
| --- | --- | --- | --- | --- |
| `capability_ref` | `capability_id` | yes | yes (`cap-arm-a`) | `artifact_id` value in the capability slot refused; `= []`, `= null`, `{}` refused by schema |
| `split_ref` | `split_id` | yes | yes (`DEVELOPMENT`) | capability-id value refused; `{"report_artifact_id":…}` refused (missing `split_id`) |
| `ranking_artifact_ref` | `artifact_id` | yes (unresolvable name) | yes (`ranked_outputs`) | **not semantically bound**: all 13 non-manifest artifact ids accepted, incl. `evaluation_report`, `evaluation_envelope`, `frozen_evaluation_inputs`, `result`, `unit_dispositions`; `{"artifact_id":"ranked_outputs","x":"y"}` refused |
| `report_artifact_ref` | `report_artifact_id` | yes | yes (`evaluation_report`) | **not semantically bound**: any registry artifact id accepted (see D2); `artifact_id` tag refused |
| `evaluation_input_refs` | `artifact_id` | yes | yes (`frozen_evaluation_inputs`) | **not semantically bound**: all 13 ids accepted, incl. `evaluation_report`, `comparison`, `result`; `[]` and duplicate ref accepted (harmless) |
| `query_refs` | `query_id` | yes | yes (full universe) | double-bound: exact-cardinality check at `verify.py:716-727`; `[]`, duplicate, subset all REFUSED `RECOMPUTATION_MISMATCH` |
| `gold_label_refs` | `artifact_id` | yes | yes (`frozen_evaluation_inputs`) | **not semantically bound**: `comparison`, `result`, `unit_dispositions`, `evaluation_report` … all accepted as "gold labels"; `[]`/duplicate accepted |
| `judgment_refs` | `artifact_id` | yes | yes | same authority hole; `[]`/duplicate accepted |
| `reviewer_refs` | `artifact_id` | yes | yes (`evaluation_report`) | same authority hole; `[]`/duplicate accepted |
| `adjudication_refs` | `artifact_id` | yes | yes (`evaluation_report`) | same authority hole; `[]`/duplicate accepted |
| `label_version_ref` | `artifact_id` | yes | yes (`frozen_evaluation_inputs`) | **not semantically bound**: any id accepted |
| `source_refs` | `source_occurrence_id` | yes | yes (`source-a`) | `revision_id` tag refused; revision value under the occurrence tag refused (disjoint authority) |
| `revision_refs` | `source_revision_id` | yes | yes (`revision-a`) | occurrence tag/value refused |
| `execution_input_refs` | `artifact_id` | yes (foreign) | yes (`comparison`, `result`) | **not semantically bound**: any of the 13 ids accepted |
| `output_artifact_refs` | `artifact_id` | yes (foreign) | yes (`result`) | **not semantically bound**: any of the 13 ids accepted |
| `coverage_refs` | `unit_id` | yes | yes (`u1`) | unit *membership* not enforced (label-id values accepted); `artifact_id` tag refused; `[]` accepted |
| `failure_refs` | `unit_id` | yes | yes (`u1`) | same as `coverage_refs` |
| `invocation_refs` | *(none)* | **NO — not in the table** | n/a | 4/4 accepted: `{"invocation_id":"gemini-real-invocation-1"}`, `{"attempt_id":"attempt-u1"}`, `{"artifact_id":"result"}`, `[]` |
| `policy_decision_refs` | *(none)* | **NO** | n/a | 2/2 accepted: `{"policy_decision_id":"egress-approved-2026"}`, `{"artifact_id":"result"}` |
| `resource_observation_refs` | *(none)* | **NO** | n/a | 6/6 accepted: foreign `artifact_id`, real `artifact_id`, `unit_id`, `attempt_id`, `space_id`, `evaluation_input_id` |

Schema-level ref-shape closure (applies to all ref fields via
`schemas/gate1/evaluation_envelope.v1.json#/$defs/typedRef` + `validate_envelope`
`descriptors.py:168-171`): non-object entry, >1 key ("extra sibling"), empty `artifact_id`,
`unit_id` as int/null/`""`, and a non-array where an array is required were all REFUSED
(`INVALID_ARTIFACT_PAYLOAD`). `coverage_refs` given as a scalar object was REFUSED.

## POSITIVE_CONTROLS
- Baseline synthetic run verifies: `run_synthetic(spec(), root)` and `verify_run(root)`
  both return `report={"accounted_units":2,"execution_status":"SUCCEEDED","label_version":
  "labels-v1","metric_name":"mean_label","metric_value":0.9,"outcome":"PASS","validity":
  "VALID"}`.
- Every one of the 17 expected-tag fields was resolvable with an in-run value and ACCEPTED,
  so the closure is **not vacuous**. 17/17 reachable, 0 structurally unreachable:
  `cap-arm-a`, `DEVELOPMENT`, `ranked_outputs`, `evaluation_report`,
  `frozen_evaluation_inputs`, `q1`+`q2`, `source-a`, `revision-a`, `comparison`, `result`,
  `u1` all exist in a default synthetic run.
- In-run `query_refs` accepted only as the **complete** universe — a subset or a superset is
  REFUSED `RECOMPUTATION_MISMATCH` (strict cardinality, not containment).
- `provider_status=UNSUPPORTED` and field omission both verify, so the fail-closed
  representation survives.
- Cross-authority values under the wrong tag are refused: `capability_id` in `split_ref`,
  `artifact_id` in `capability_ref`/`coverage_refs`/`failure_refs`, `revision_id` in
  `source_refs`, `occurrence_id` in `revision_refs`, `unit_id` in `evaluation_input_refs`,
  `artifact_id` in `source_refs`.
- Accepted-envelope verdicts are never report-visible: for every accepted tamper the
  recomputed `report` stayed byte-identical to baseline (`report delta: NONE`), but
  `VerifiedRun.artifact_bytes` did contain the tampered envelope, so the accepted claim is
  persisted inside the verified/closed run root.

## FIELD_COVERAGE_AUDIT
Source of truth: `COMMON_ENVELOPE_FIELDS` + `EVALUATION_ONLY_FIELDS`
(`src/gate1/descriptors.py:73-82`) and the shipped
`schemas/gate1/evaluation_envelope.v1.json` (28 declared properties). "bound?" answers
"does any verifier check tie this field's value to the run's own declared/derived state?"
Every field below is schema-legal in the evaluation envelope (probed individually).

| envelope field | bound? | verdict |
| --- | --- | --- |
| `comparison_id` | yes — `verify.py:707-708` vs `comparison.json` | bound |
| `arm_id` | yes — `verify.py:709-710` vs declared arm set | bound |
| `ranking_artifact_digest` | yes — `verify.py:840-841` recomputed from `ranked_outputs.jsonl` | bound (integrity) |
| `query_refs` | yes — closure + exact-set check `verify.py:716-727` | bound |
| `capability_ref`, `split_ref`, `source_refs`, `revision_refs`, `coverage_refs`, `failure_refs` | yes — closure vs descriptor/split/occurrence/revision/split-value sets | bound (membership only) |
| `ranking_artifact_ref` | membership only — any of 14 registry ids resolves | unbounded-but-apparently-not-harmful -> D2 |
| `report_artifact_ref` | membership only | **unclosed hole** -> D2 |
| `evaluation_input_refs` | membership only; the frozen-inputs identity is never required | **unclosed hole** -> D2 |
| `gold_label_refs`, `judgment_refs`, `reviewer_refs`, `adjudication_refs`, `label_version_ref` | membership only; may name an artifact carrying no labels | **unclosed hole** -> D2 |
| `execution_input_refs`, `output_artifact_refs` | membership only | **unclosed hole** -> D2 |
| `stage_status` | enum only; never compared to `result.json`/`evaluation_report.json` `execution_status` | **unclosed hole** -> D3 |
| `provider_status` | claim-class guard only (`verify.py:740-744`) | bound for the invocation dimension only |
| `invocation_refs` | **not in the expected-tag table; never read by the verifier** | **unclosed hole** -> D1 |
| `policy_decision_refs` | **not in the table; never read** | **unclosed hole** -> D1 |
| `resource_observation_refs` | **not in the table; never read** | **unclosed hole** -> D1 |
| `run_id` | type/non-empty only (`descriptors.py:172-176`); no cross-check exists | unbound -> D2 (identity) |
| `attempt_id` | type/non-empty only; no cross-check exists | unbound -> D2 (identity) |
| `protocol_id` | type/non-empty only; no cross-check exists | unbound-but-harmless (prose identity only; no protocol artifact is declared by the registry, so nothing to bind to) |

Also worth noting: `universe["artifacts"]` is built from **all** registry specs
(`verify.py:621`) and therefore includes `artifact_manifest` itself; `{"artifact_id":
"artifact_manifest"}` is accepted in every `artifact_id`-tagged field.

## FALSIFIED_HYPOTHESES
1. **H1 — "the closure accepts a foreign/dangling reference in one of its 17 fields."**
   False. 17/17 fields refused both a foreign name and a well-tagged dangling name with
   `INVALID_TYPED_REFERENCE`; no counterexample appeared in 218 attack attempts.
2. **H2 — "the `provider_status` guard can be bypassed by a JSON-expressible value."**
   False. A `str` subclass with value `SUCCESS` (including one whose `__eq__` is hostile)
   is refused, and a JSON round trip erases subclasses anyway. The only guard misses
   (`__eq__`-hostile instance, `frozenset`) are not JSON-expressible.
3. **H3 — "a duplicate JSON key in the envelope lets the last/first value win."**
   False — `canonical_json_loads` refuses with `NON_CANONICAL_ARTIFACT_BYTES`.
4. **H4 — "`provider_status` asserted in a different artifact of the same run is caught by
   the claim-class guard."** False in attribution, true in effect: it is refused earlier by
   the artifact schema (`INVALID_ARTIFACT_PAYLOAD`), never by the guard. The guard only
   ever sees `evaluation_envelope.json`.
5. **H5 — "the reference closure accepts an undeclared extra sibling key, a non-object
   entry, a wrong tag, or an empty id."** False — all four refused
   (`INVALID_ARTIFACT_PAYLOAD`), because the shipped schema and `validate_envelope` are
   stricter than the closure loop.
6. **H6 — "a pre-evaluation envelope can assert SUCCESS while the evaluation envelope is
   clean."** The premise is unreachable in this commit: `validate_envelope` is called with
   `kind="evaluation"` only (`control.py:227`, `verify.py:811`); no `ranking`/`candidate`/
   `arm_output` envelope is ever persisted, loaded or verified — the registry declares
   exactly one envelope artifact (`artifacts.py:86`) and `verify_run` reads exactly one
   (`verify.py:810`). The three other envelope schemas are dead weight on the read path.
   Consequence for the mission question: the guard runs **only** for the evaluation
   envelope, and there is no second envelope that could carry the assertion instead.
7. **H7 — "empty ref lists and duplicate refs are refused."** False — `[]` and duplicate
   entries are accepted in every list-valued field except `query_refs`. Recorded as
   harmless-schema-clean rather than a defect, because an empty list asserts no identity.
8. **H8 — "an `artifact_id` is validated in one authority and a query/unit id is properly
   refused when cross-used."** Partially false: the wrong-tag cross-use is refused, but the
   *same-tag, wrong-artifact* case is accepted (D2).
9. **H9 — "omitting `provider_status` altogether is caught."** False (fail-closed by
   design): the field is optional and `envelope.get` returns `None`, which asserts nothing.

## CONFIRMED_DEFECTS
### D1 | SEVERITY=CRITICAL | FILE=src/gate1/verify.py:757-775
- INVARIANT_AT_RISK / The commit's own stated invariant ("every typed reference in the
  evaluation envelope must resolve inside this closed run", `verify.py:750-756`) and the
  architecture rule "record source identity/revision, run/attempt identity, artifact
  provenance, model/tool/config identity … for every derived claim" (AGENTS.md 10). A
  synthetic-v1 run must not be able to archive an invocation / policy-decision / resource
  observation that this run never declared.
- REPRODUCTION / `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/e1/repro_e1.py
  --dest /tmp/e1/repro` → `D1-invocation_refs-foreign OK`, `D1-policy_decision_refs-foreign
  OK`, `D1-resource_observation_refs-foreign OK` (all `ACCEPTED`). Against the settled
  template root (`/tmp/e1/repro/template`) the probe copies the root, sets
  `invocation_refs=[{"invocation_id":"gemini-real-invocation-1"}]`, rewrites the envelope
  with `canonical_json_bytes`, recomputes the `artifact_manifest.json` entry digest, and
  calls `gate1.verify.verify_run` (`/tmp/e1/repro_e1.py:63-85`).
- OBSERVED / `verify_run` returned a `VerifiedRun` with
  `report={"accounted_units":2,"execution_status":"SUCCEEDED","outcome":"PASS",…}` while the
  persisted envelope was
  `{"…","invocation_refs":[{"invocation_id":"gemini-real-invocation-1"}],"policy_decision_refs":[{"policy_decision_id":"egress-approved-2026"}],"resource_observation_refs":[{"artifact_id":"real-gpu-telemetry"}],"run_id":"synthetic-run-1","stage_status":"SUCCEEDED"}`.
  The same three fields also accepted a real in-run-but-wrong-tag value (`artifact_id`,
  `unit_id`, `attempt_id`, `space_id`, `evaluation_input_id`) and `[]`. A single envelope
  carrying **all 24 claim-bearing fields** at once (foreign run/attempt/protocol identity,
  foreign invocations, foreign policy decisions, foreign resource observations, every
  `artifact_id` field redirected to a non-authoritative artifact, `stage_status=SUCCEEDED`)
  was ACCEPTED with and without `provider_status=UNSUPPORTED`
  (`/tmp/e1/out_all.json`, cases `ALL-hostile-no-provider_status`,
  `ALL-hostile-plus-provider_status-UNSUPPORTED`).
- EXPECTED / Every field in the `COMMON_ENVELOPE_FIELDS` reference set
  (`descriptors.py:84` `_REF_FIELDS` already lists `invocation_refs`,
  `policy_decision_refs`, `resource_observation_refs` as typed refs) must have a declared
  expected tag and a declared authority set, exactly like the 17 fields that are in the
  table. `invocation_id`/`policy_decision_id` are already members of the schema's
  `typedRef` vocabulary (`schemas/gate1/evaluation_envelope.v1.json` `$defs.typedRef`), so
  the tags exist and only the verifier-side table is missing them.
- SUGGESTED_BOUNDED_FIX / Extend `expected_tags` with
  `"invocation_refs": ("invocation_id", <invocation ids declared by this run>)`,
  `"policy_decision_refs": ("policy_decision_id", <policy decision ids declared by this
  run>)`, and `"resource_observation_refs": (<the tag the run declares for resource
  observations>, <that authority set>)`. For the current synthetic root shape the run
  declares no invocation, policy decision or resource observation at all, so the
  fail-closed authority set is the empty frozenset and every non-empty list is refused; the
  final two entries become live again when a later root shape declares them. Removing the
  three keys from `_REF_FIELDS` instead would be a contract weakening, not a fix.

### D2 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:757-775, :621
- INVARIANT_AT_RISK / Typed-ref provenance: a field whose name names one authority must not
  be satisfiable by an unrelated artifact of the same run. The commit message claims refs
  are bound to "the registry's declared artifact ids" per field, with each field having "one
  expected tag and one authority set" — the authority set is in fact the same
  (all-14-artifacts) set for ten different fields, so the per-field authority is git-blame
  only, not verifier-enforced.
- REPRODUCTION / as D1, plus the artifact-swap sweep in `/tmp/e1/probe_language2.py`:
  13 registry ids × 5 fields (`ranking_artifact_ref`, `evaluation_input_refs`,
  `report_artifact_ref`, `gold_label_refs`, `output_artifact_refs`) = 65/65 ACCEPTED.
  Minimal one-liners from the reproducer: `D3-ranking_artifact_ref-other-artifact`,
  `D3-evaluation_input_refs-other-artifact` (both ACCEPTED).
- OBSERVED / `ranking_artifact_ref={"artifact_id":"evaluation_report"}`,
  `evaluation_input_refs=[{"artifact_id":"evaluation_report"}]`,
  `report_artifact_ref={"report_artifact_id":"comparison"}`,
  `gold_label_refs=[{"artifact_id":"comparison"}]`,
  `output_artifact_refs=[{"artifact_id":"unit_dispositions"}]` all verify. The same is true
  of `{"artifact_id":"artifact_manifest"}` (the registry id of the manifest itself is in
  `artifact_ids` because `verify.py:621` maps over every registry spec).
  `run_id="real-run-2026-09-25"`, `attempt_id="real-attempt-9999"`,
  `protocol_id="real-human-review-protocol"` also verify (no run identity is declared
  anywhere else in the root, so nothing contradicts them).
- EXPECTED / The artifact authority for a field must be the *identity the field names*:
  `ranking_artifact_ref` → the ranked-outputs artifact; `evaluation_input_refs` /
  `gold_label_refs` / `judgment_refs` / `reviewer_refs` / `adjudication_refs` /
  `label_version_ref` → the frozen-evaluation-inputs (label) artifact; `report_artifact_ref`
  → the evaluation-report artifact; `execution_input_refs` → the declared pre-evaluation
  inputs. `run_id`/`attempt_id` must name the run/attempt the root declares (or be refused
  when the root declares none).
- SUGGESTED_BOUNDED_FIX / Add one line per field mapping it to the singleton authority set
  derived from the registry spec (`frozenset({spec.artifact_id})` for the identity the field
  names) instead of the global `artifact_ids`; exclude `artifact_manifest` from
  `universe["artifacts"]` because no envelope field may reference the manifest. For
  `run_id`/`attempt_id`, either declare the run/attempt identity in `result.json` and
  compare, or refuse a non-empty value that the root cannot corroborate. World claim
  materialized by the current behaviour: a verified, sealed synthetic run root that
  archives "the evaluation consumed the evaluation *report* as its frozen inputs" and "the
  gold labels are comparison.json".

### D3 | SEVERITY=CRITICAL | FILE=src/gate1/verify.py:730-744 (`stage_status` not in the guarded set)
- INVARIANT_AT_RISK / The claim class itself. `docs/architecture/CANONICAL_CONTRACTS.md:76`
  ("`stage_status` … A terminal attempt records execution only") and
  `docs/research/pre-astra/cross-critiques/06-global-consistency.md:204-211` establish that
  `stage_status` is the *stage-execution* namespace and that `provider_status` "cannot imply
  stage success". The guard's own rationale — SUCCESS/PARTIAL/FAILED/ESCALATED "describe an
  actual provider invocation, so inside a synthetic run it is a fabricated observation" —
  applies with equal force to `stage_status=SUCCEEDED`: it asserts that the evaluation stage
  really ran and terminated successfully. Nothing in the run happened.
- REPRODUCTION / `/tmp/e1/probe_provider_closure.py` cases `stage_status=SUCCEEDED`,
  `=PARTIAL`, `=FAILED`, `=RUNNING`, `=CANCELLED`, `=BLOCKED`, `=PLANNED`: all ACCEPTED.
  `/tmp/e1/probe_materialize.py` case B additionally shows the envelope can assert
  `stage_status=FAILED` while the verified report says `execution_status=SUCCEEDED`
  (`/tmp/e1/repro_e1.py` case `D2-stage_status-FAILED`).
- OBSERVED / `stage_status` is enum-checked by the schema and validated for
  type/non-emptiness by `validate_envelope` (`descriptors.py:172-178`), but it is never
  compared with `result.json`'s and `evaluation_report.json`'s `execution_status`, and it is
  not in `_SYNTHETIC_FORBIDDEN_PROVIDER_STATUS`. Seven of seven legal values verify inside a
  synthetic run, including the value that contradicts the run's own recomputed
  `execution_status`.
- EXPECTED / Under `run_shape=synthetic-v1` no envelope field may assert that a real stage
  executed. Either the synthetic claim class refuses the execution-asserting stage statuses
  (the same four-ish set as the provider guard, plus at least `RUNNING`), or `stage_status`
  must be bound to the recomputed `execution_status`/validity so the envelope cannot
  contradict `result.json`.
- SUGGESTED_BOUNDED_FIX / Extend `_verify_envelope_claim_class` with a stage-status check
  driven by the same claim-class predicate, and add the envelope-vs-`result.json`
  `stage_status`/`execution_status` consistency check next to the digest recomputation at
  `verify.py:840-841`. The producer currently emits `"stage_status":"SUCCEEDED"`
  (`control.py:215-227`), so the fix and the producer's synthetic-v1 default must move
  together — otherwise the baseline synthetic run stops verifying.
  World claim materialized by the current behaviour: a synthetic run root that verifies
  while asserting `stage_status: "SUCCEEDED"` — i.e. that the evaluation stage really
  executed — carrying only the `provider_status` omission as its disclaimer.

### D4 | SEVERITY=MINOR | FILE=src/gate1/verify.py:741
- INVARIANT_AT_RISK / Fail-closed typed failure: the verifier's documented discipline
  (`verify.py:141-151` comment: a non-string that "would raise TypeError for an unhashable
  value, escaping the closed vocabulary" must be a typed refusal) is not applied to the
  claim-class guard.
- REPRODUCTION / `/tmp/e1/probe_guard.py` "DIRECT GUARD CALLS":
  `_verify_envelope_claim_class({"provider_status": ["SUCCESS"]})` → `RAW_EXCEPTION
  TypeError: cannot use 'list' as a set element`; `{"provider_status":
  {"provider_status": "SUCCESS"}}` → same; `_verify_envelope_claim_class(None)` →
  `AttributeError: 'NoneType' object has no attribute 'get'`.
- OBSERVED / Raw `TypeError`/`AttributeError` instead of `Gate1Error`. Not reachable
  through the public `verify_run` path because `validate_envelope` runs first and refuses a
  non-string `provider_status` and a non-mapping envelope.
- EXPECTED / Any malformed envelope value reaching a verifier helper should fail closed
  with a typed `ErrorCode`, not escape as a Python exception, so a future reordering of the
  verifier steps cannot turn the "validated first" ordering into a soundness hole.
- SUGGESTED_BOUNDED_FIX / Guard the membership test:
  `if isinstance(provider_status, str) and provider_status in
  _SYNTHETIC_FORBIDDEN_PROVIDER_STATUS:` and let `validate_envelope` own the type
  refusal; add `if not isinstance(envelope, Mapping): return` (or a typed
  `INVALID_ENVELOPE`) at the top of `_verify_envelope_claim_class`.

## EVIDENCE
- Probe scripts (all under `/tmp/e1/`, repo untouched): `harness.py` (root builder,
  envelope rewriter + manifest digest repair, attempt classifier), `probe_provider_closure.py`,
  `probe_guard.py`, `probe_matrix.py`, `probe_language.py`, `probe_language2.py`,
  `probe_edge.py`, `probe_unbounded.py`, `probe_materialize.py`, `probe_coverage.py`,
  `probe_all.py`, `repro_e1.py`. Raw per-attempt JSON: `/tmp/e1/out_*.json`.
- Self-contained reproducer (reruns the eight defects plus the two guard controls):
  `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/e1/repro_e1.py --dest /tmp/e1/repro`
  → `REPRODUCED 11/11`, exit 0.
- Counts: `ATTEMPTS_TOTAL=448` (445 run-root attempts + 3 direct helper calls);
  `REFUSED_TYPED=220` (`INVALID_TYPED_REFERENCE` 117, `INVALID_ARTIFACT_PAYLOAD` 77,
  `RECOMPUTATION_MISMATCH` 12, `SYNTHETIC_RESOLUTION_FORBIDDEN` 10,
  `NON_CANONICAL_ARTIFACT_BYTES` 1); `ACCEPTED=187` (of which 181 are legitimate in-run
  positive controls / schema-legal empty-or-duplicate refs and 6 are D1–D3 escapes);
  `RAW_EXCEPTIONS=3` (all three from direct `_verify_envelope_claim_class` calls, none via
  `verify_run`).
- Code anchors read: `src/gate1/verify.py` (141-151, 566-636, 639-727, 730-744, 747-790,
  793-904), `src/gate1/descriptors.py` (73-93, 155-197), `src/gate1/artifacts.py`
  (86-89, 482-548), `src/gate1/control.py` (215-232, 307-318),
  `schemas/gate1/evaluation_envelope.v1.json` (28 properties, `$defs.typedRef`),
  `tests/gate1/unit/test_framework_verifier.py:976-1059`,
  `tests/gate1/integration/test_synthetic_roundtrip.py`.
- Contract anchors: `docs/architecture/CANONICAL_CONTRACTS.md:76` (stage vs provider status
  namespaces), `docs/research/pre-astra/cross-critiques/06-global-consistency.md:204-211`,
  `AGENTS.md` 10 and 13. The phrase "claim class" and the identifier "J2-R1" do not appear
  anywhere under `docs/` in this worktree (`grep -rn "claim class\|J2-R1" docs/` → no
  matches), so the guarded invariant is grounded on the commit message plus the two status
  contracts above rather than on a spec paragraph.
- `git status --short` in the worktree is clean; the only write performed by this lane is
  this memo.
