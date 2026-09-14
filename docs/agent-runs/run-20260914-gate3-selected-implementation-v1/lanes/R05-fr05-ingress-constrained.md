# Lane R05-fr05-ingress-constrained

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R05-fr05-ingress-constrained` |
| Kind | RED (tests only) |
| FR | FR-05 (MAJOR) — ingress constrained fields and observation-group idempotency |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (`docs(gate3-selected): integrate discovery wave 1 memos; issue root rulings R-01..R-03`) |
| Branch | `red/R05-fr05-ingress-constrained` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R05-fr05-ingress-constrained` |
| Writable paths (assigned) | `tests/gate3/test_fr05_ingress_constrained.py`, `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R05-fr05-ingress-constrained.md` |
| Head SHA after commit | Reported in the lane handoff message (a file cannot contain the SHA of the commit that adds it) |
| Verdict | `RED_CONFIRMED` — 8 RED test methods failing for the intended reasons; 9 guards green |

## 2. Scope and question answered

Author the FR-05 RED module (tests only) for the selected-candidate branch: demonstrate, on the exact
base SHA and for the authority-derived reason, that (a) malformed constrained-field input can escape
`validate_candidate` as a Python exception, (b) the derived `observation_group_key` carries no
Stage-attempt logical idempotency identity, and (c) certain malformed container forms are admitted
rather than rejected. Also lock, as guards, the FR-05 acceptance cases that are already satisfied
(original M-8 mutations, bool endpoints, Cold list/dict enum shapes) plus the positive control and the
canonical downgrade path. Not done: no production code, schema, or existing test was edited; no
network; no subagents; `schemas/gate3/ingress_candidate.json` untouched (FR-10-owned, root ruling
R-03.2); `src/gate3/ingress.py` untouched.

## 3. Authority read

Read in full or in the scoped sections, all as present in this worktree at base SHA
`1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

| Authority | Sections read |
| --- | --- |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` | whole file (§2 absolute rules, §4 RED requirements, §6 memo format) |
| `AGENTS.md`, `tests/gate3/AGENTS.md`, `src/gate3/AGENTS.md` | whole files |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` | whole file; §3 evidence classes, §4 FR-05, §5 adoption matrix, §6 dependencies, §8 test discipline |
| `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` | Appendix A.1 only (`:7781-7843`) |
| `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` | §6 (`:360-399`), §10 (`:441-460`) |
| `.../reference/FINAL_RECONCILIATION.79b8b526.md` | grepped `FR-05`, `M-8`, `ingress`, `observation_group`; read `:120-150`, `:229-239`, `:381-382`, `:432-437`, `:483-484` |
| `docs/architecture/CANONICAL_CONTRACTS.md` | `:28-32` (Stage attempt: "ID, idempotency key…"), `:150-156` (run/attempt/idempotency) |
| `schemas/gate3/run_manifest.json` | `required`, `attempt_id`, `idempotency_key` |
| `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md` | `:168-190` (ingress identity/dedupe rules) |
| Peer discovery memos (read-only, other worktrees, bonus) | `disc/L03-ingress-hardening:docs/agent-runs/.../lanes/L03-ingress-hardening.md` (all 303 lines), `disc/L11-candidate-b-extraction:docs/agent-runs/.../lanes/L11-candidate-b-extraction.md` §7 T3/R2 |

### 3.1 FR-05 binding acceptance — VERBATIM

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:78-82`:

> ### FR-05 — Ingress constrained fields and observation-group idempotency
> **Severity:** MAJOR
> **Affected:** `ingress.py`, ingress schema/tests.
> **Required result:** preserve A's canonical ingress model; include Stage-attempt idempotency identity in observation grouping; malformed scalar/container forms reject deterministically without exceptions.
> **Acceptance:** original M-8 attacks, bool endpoints, and list/dict enum-shaped inputs produce deterministic dispositions and never `TypeError`.

Candidate-B adoption row, `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:154`:

> | M-8 mutation battery | TEST_ONLY | extend with Cold list/dict enum cases |

`FINAL_RECONCILIATION.79b8b526.md:233-239`:

> - **Root defect:** A's canonical ingress is the correct host but its observation-group key omits the canonical Stage-attempt idempotency key; B's standalone validator can throw on unhashable enum-shaped malformed values.
> - **Remedy:** keep A reject/downgrade/original-claim engine; bind `observation_group_key` to Stage idempotency identity; ensure every constrained field deterministically rejects malformed scalar/container forms without exception.
> - **Acceptance test:** original six M-8 mutations + bool endpoints + list/dict `provider_status` + list/dict `method_kind` produce deterministic dispositions, never `TypeError`; retries sharing logical Stage idempotency collapse to one observation group.

Design §6, `2026-09-13-gate3-editing-qc-approved-design.md:390-393`:

> - **No corroboration by row volume**, enforced through the derived `observation_group_key` (a digest over producer + configuration + input set, bound to the canonical Stage-attempt idempotency key). Assertions sharing a group key are **one observation**; **no projection may count rows within one group as multiple observations.**

Design §6 reject/downgrade precedence, `:369-370` and `:380-386`:

> **Reject-before-downgrade precedence.** The reject predicate is evaluated **before** any downgrade.
> **Downgrade (admit + record, never silent, never overwriting):** a **mis-typed** claim … with the original claim retained as a **first-class record** …

`docs/architecture/CANONICAL_CONTRACTS.md:153-154`:

> The logical idempotency key is separate from the attempt ID and content digests.

A.1 frozen normative shape, `2026-09-13-gate3-editing-qc-implementation.md:7824-7831` — `invocation_provenance` is
an object with `additionalProperties:false`, `required:["method_kind","tool","derivation","config_digest"]`, and
(already declared) optional `rank`/`score`. The on-disk `schemas/gate3/ingress_candidate.json` currently omits
`rank`/`score` — drift owned by FR-10.

## 4. Observed facts

All probes run with `cd <worktree> && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 <probe>` on
Python 3.14.7, base SHA `1ef3d1c8…`; probe scripts in `/tmp` (never in the repo).

**F1 — the group-key payload and its single call site.**
`src/gate3/ingress.py:24-26`:

```
def observation_group_key(producer_kind,invocation_ref,config_digest,input_digests):
    payload="|".join([producer_kind,invocation_ref,config_digest,*sorted(input_digests)])
    return hashlib.sha256(payload.encode()).hexdigest()
```

`src/gate3/ingress.py:93` is the only call site:
`record["observation_group_key"]=observation_group_key(raw["producer_kind"],raw["invocation_ref"],raw.get("config_digest","") … ,raw.get("input_coverage") or [])`.
The payload contains **no** attempt/idempotency participant. Grep of `src/ tests/ scripts/` finds no other
producer or consumer of `observation_group_key`.

**F2 — `invocation_ref` has no type guard; a non-string value raises out of `validate_candidate`.**
Command: `PYTHONPATH=src python3 /tmp/r05_probe.py`. Measured dispositions for
`dict(BASE, invocation_ref=V)`:

```
invocation_ref=['v'] -> RAISED TypeError: sequence item 1: expected str instance, list found
```

The traceback terminus is `src/gate3/ingress.py:93` → `:25`. The same escape occurs for `{'k':'v'}`,
`{'v'}`, `('v',)`, `b'v'`, `frozenset({'v'})`, `object()`, `1j`, `range(2)`. `producer_kind` was
checked separately and **does not** raise (caught by `PRODUCER_KIND_OUTSIDE_CANONICAL_SET`,
`ingress.py:54`); `producer_kind`/`invocation_ref` are the only two payload participants at `:25`, and
`invocation_ref` is the unguarded one.

**F3 — a non-mapping `raw` raises.** Command: `PYTHONPATH=src python3 /tmp/r05_probe.py`:

```
raw=None   -> RAISED TypeError: argument of type 'NoneType' is not a container or iterable
raw='str'  -> RAISED AttributeError: 'str' object has no attribute 'get'
raw=5      -> RAISED TypeError: argument of type 'int' is not a container or iterable
raw=[1]    -> RAISED AttributeError: 'list' object has no attribute 'get'
raw=[]     -> RAISED AttributeError: 'list' object has no attribute 'get'
raw=set()  -> RAISED AttributeError: 'set' object has no attribute 'get'
raw=()     -> RAISED AttributeError: 'tuple' object has no attribute 'get'
```

Cause: `reject_predicate` does `k not in raw` (`ingress.py:46`) then `raw.get(...)` (`:47`).

**F4 — a malformed top-level `invocation_provenance` is ADMITTED and reaches the record verbatim.**
`invocation_provenance` is in `A1_OPTIONAL_FIELDS` (`ingress.py:22`), so `ingress.py:88` copies a
caller-supplied value into the record **without** `_valid_provenance`. Command:
`PYTHONPATH=src python3 /tmp/r05_probe2.py`:

```
--- top-level invocation_provenance={} escapes validation ---
disposition ADMITTED
record invocation_provenance = {}
A.1 schema errors for that record: ["$.invocation_provenance: missing required 'method_kind'",
 "$.invocation_provenance: missing required 'tool'", "$.invocation_provenance: missing required 'derivation'",
 "$.invocation_provenance: missing required 'config_digest'"]
```

Same for `invocation_provenance={'method_kind':'bogus',…}` (ADMITTED), `=[]` (ADMITTED, list copied into
the record), and `={'method_kind':'deterministic'}` (ADMITTED). This is M-8 mutation #3
(`invocation_provenance={}`) in its only currently reachable spelling.

**F5 — the Stage-attempt identity is not an input at all.** `PYTHONPATH=src python3 /tmp/r05_probe2.py`:

```
RAISED TypeError: validate_candidate() got an unexpected keyword argument 'stage_idempotency_key'
RAISED TypeError: observation_group_key() got an unexpected keyword argument 'stage_idempotency_key'
```

**F6 — three distinct attempts collapse to one group key.** Command:
`PYTHONPATH=src python3 /tmp/r05_probe.py`:

```
attempt-1 disposition ADMITTED key 4806a6ffb0691db46762984964e853a08b35d7a31f437c0c78cdf8bc109fdc78
attempt-2 disposition ADMITTED key 4806a6ffb0691db46762984964e853a08b35d7a31f437c0c78cdf8bc109fdc78
keys equal? True
```

**F7 — `rank`/`score` reachability (raised per lane packet; memo only, not a RED).**
`INVOCATION_PROVENANCE_SHAPE` (`ingress.py:20`) is
`('method_kind','tool','derivation','config_digest')`. Measured (`/tmp/r05_probe2.py`):

```
rank reachable in A shape tuple? False
score reachable in A shape tuple? False
--- rank/score supplied inside A's `method` dict ---
disposition ADMITTED   (record invocation_provenance = method_kind/tool/derivation/config_digest only —
                        rank/score silently DROPPED; the record is A.1-schema-valid)
--- rank/score supplied at top level ---
disposition DOWNGRADED downgrades=['RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE']
provenance key present? False        (no invocation_provenance key is emitted at all)
```

So design §6's "provider rank/score used as order/precision/status → invocation-scoped provenance
only" is unreachable in two independent ways: `_recorded_provenance` (`:28-31`) never emits
`rank`/`score`, and `_valid_provenance` (`:33-36`) requires `set(p)==set(INVOCATION_PROVENANCE_SHAPE)`
so a `method` dict *carrying* `rank`/`score` would not even be inspected (it is silently reduced).
A fix requires changing `INVOCATION_PROVENANCE_SHAPE` and `_recorded_provenance` in
`src/gate3/ingress.py`; the on-disk schema also lacks `rank`/`score`, which is FR-10's A.1 drift.
Not asserted here (out of FR-05's literal acceptance clause; L03 §4.5/G5 says do not widen without
controller authorization).

**F8 — the already-satisfied half (guards).** Measured `REJECTED`, no exception, with reason codes:
the six canonical M-8 mutations (`method.method_kind='bogus'`, `provider_status=None`, `method={}`,
`evidence_assertion_refs=[1,2]`, string `start`/`end`, `config_digest=123`), bool endpoints, and
list/dict enum shapes for `time_domain`/`evidence_class`/`producer_kind`/`assertion_status`/
`refinement_eligibility`/`provider_status`. Consistent with L03 (0 of 50 primary cases raise; the
reconciliation's unhashable-enum defect belongs to B's set-based validator, REJECT unchanged).

**F9 — baseline suite.** Command:
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
without this lane's module: `Ran 79 tests … OK (skipped=1)` (pre-existing skip; exit 0). With the new
module: `Ran 96 tests … FAILED (failures=35, skipped=1)`.

## 5. Analysis

Per-requirement status. OBSERVED vs INFER is labelled.

1. **OBSERVED — the group key omits the Stage-attempt logical idempotency identity.** `ingress.py:24-26`
   digests `producer_kind | invocation_ref | config_digest | sorted(input_coverage)`; `producer_attempt_id`
   (the only attempt-ish A.1 field) is absent from the payload, and no idempotency input exists (F5, F6).
   The canonical logical identity is the run manifest's `idempotency_key`, which
   `CANONICAL_CONTRACTS.md:153-154` says is **separate from the attempt ID**. → RED (r4, r5, r8).
2. **OBSERVED — `invocation_ref` is unguarded and a malformed container escapes as `TypeError`** (F2).
   FR-05 forbids `TypeError` and requires a deterministic rejection. → RED (r1).
3. **OBSERVED — the module-level helper is not total** (F2/F5): non-string/`None` participants and
   mixed `input_digests` raise from `"|".join`/`sorted`. → RED (r2, r3).
4. **OBSERVED — a non-mapping `raw` escapes as `TypeError`/`AttributeError`** (F3). FR-05's required
   result says malformed scalar/container forms reject deterministically without exceptions. → RED (r6).
5. **OBSERVED — a malformed top-level `invocation_provenance` is ADMITTED into the record and fails
   A.1** (F4). This is authoritative: the lane packet's requirement 1 lists `invocation_provenance={}`
   as a canonical M-8 attack that must yield a non-`ADMITTED` disposition, and A.1 makes
   `invocation_provenance` a closed required-member object. → RED (r7). *INFER:* the natural GREEN
   shape is to treat a present `invocation_provenance` like `method` and route it through
   `_valid_provenance`; the exact reason token is GREEN's choice (the test only requires `REJECTED`
   plus a non-empty reason list).
6. **OBSERVED — guards already hold** (F8): the original six M-8 mutations, bool endpoints, Cold
   list/dict enum shapes, the honest A.1 positive control, and the source-domain downgrade with
   `original_claim` preservation. Reported as `ALREADY_PASSES`, not counted as RED.
7. **OBSERVED — `precision` container input is non-`ADMITTED` but `DOWNGRADED`, not `REJECTED`** (F8
   probe). L03 G5 marks this outside FR-05's scope. Locked as guard g5 with a tolerant assertion
   (`≠ ADMITTED` plus a code in `reason_codes` or `downgrades`); **not** asserted to be `REJECTED`.
8. **INFER (flagged, not tested)** — the r4/r5/r8 keyword interface is a RED-defined contract. The
   controller ruling directs option (a): the identity is a keyword-only input threaded from the
   top-level call, never an in-record field (an in-record field would break
   `tests/gate3/test_schemas.py::test_a1_runtime`, since A.1 sets `additionalProperties:false`).
   GREEN must implement exactly:
   `observation_group_key(producer_kind, invocation_ref, config_digest, input_digests, *, stage_idempotency_key=None) -> str`
   and `validate_candidate(raw, *, stage_idempotency_key=None) -> dict`. If GREEN threads the identity
   through a different surface, the root must amend this RED module (it is the interface definition).
9. **INFER (boundary)** — a non-mapping `raw` is not one of L03's 50 primary cases (all used a mapping
   raw), so r6 is this lane's own measured RED, not a repeat of L03.

## 6. Deliverable detail — RED designs and observed failures

Module: `tests/gate3/test_fr05_ingress_constrained.py` (new, 17 test methods: 8 RED, 9 guards).
Command:

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R05-fr05-ingress-constrained
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest tests.gate3.test_fr05_ingress_constrained -v
```

Observed at base SHA `1ef3d1c8…`:

```
Ran 17 tests in 0.008s
FAILED (failures=35)
```

35 subTest failures, all inside the 8 RED methods; 0 errors; all 9 guard methods `ok`.

### 6.1 RED methods (observed failing for the intended reason)

| # | Test method | Exact input / setup | Assertion | Observed failure text (base SHA) |
| --- | --- | --- | --- | --- |
| r1 | `test_r1_invocation_ref_malformed_container_rejects_without_exception` | `dict(BASE_A1, invocation_ref=V)` for `V ∈ {['v'], {'k':'v'}, {'v'}, ('v',), b'v', frozenset({'v'}), object(), 1j, range(2)}` | no exception; `disposition=='REJECTED'`; a reason code containing `INVOCATION_REF` | `TypeError: sequence item 1: expected str instance, list found` (raised at `src/gate3/ingress.py:93` → `:25`) ×9 |
| r2 | `test_r2_observation_group_key_helper_never_raises_for_malformed_participants` | 8 explicit `observation_group_key(**call)` calls with container/`None` participants and `input_digests=['a',1]` | returns `str`, no exception | `TypeError: sequence item 1: expected str instance, dict/list/bytes/NoneType found`; `TypeError: '<' not supported between instances of 'int' and 'str'` ×8 |
| r3 | `test_r3_observation_group_key_helper_accepts_stage_idempotency_identity` | `observation_group_key('model','inv','cfg',[], stage_idempotency_key='IDEM-stage-1' / 'IDEM-stage-2')`, plus the 4-arg baseline | both are `str`, differ from each other and from the baseline | `TypeError: observation_group_key() got an unexpected keyword argument 'stage_idempotency_key'` ×1 |
| r4 | `test_r4_distinct_logical_stage_idempotency_yields_distinct_group_keys` | `validate_candidate(dict(GROUP_BASE, producer_attempt_id='attempt-1'), stage_idempotency_key='IDEM-stage-1')` vs `…'attempt-2'`/`'IDEM-stage-2'` | both `ADMITTED`; different `observation_group_key` | `TypeError: validate_candidate() got an unexpected keyword argument 'stage_idempotency_key'` ×1 |
| r5 | `test_r5_genuine_retry_shares_logical_stage_idempotency_and_collapses` | same as r4 but **same** `stage_idempotency_key='IDEM-stage-1'`, `producer_attempt_id` `attempt-1`/`attempt-2` | identical `observation_group_key` | same unexpected-keyword `TypeError` ×1 |
| r6 | `test_r6_non_mapping_raw_input_rejects_deterministically_without_exception` | `raw ∈ {None, 'str', 5, 3.5, [1], [], (), set(), b'x', True}` | `REJECTED`, non-empty reason codes, identical on repeat | `TypeError: argument of type 'NoneType'/'int'/'float'/'bool' is not a container or iterable`; `AttributeError: 'str'/'list'/'tuple'/'set'/'bytes' object has no attribute 'get'` ×10 |
| r7 | `test_r7_malformed_top_level_invocation_provenance_rejects_without_exception` | `dict(BASE_A1, invocation_provenance=P)` for `P ∈ {{}, [], {'method_kind':'deterministic'}, {'method_kind':'bogus','tool':'t','derivation':'d','config_digest':'c'}}` | `REJECTED`, non-empty reason codes | `AssertionError: 'ADMITTED' != 'REJECTED'` ×4; record carries `invocation_provenance={}` (A.1: 4 missing-required errors) |
| r8 | `test_r8_canonical_logical_identity_is_the_run_manifest_idempotency_key` | schema read of `schemas/gate3/run_manifest.json` + two `validate_candidate(..., stage_idempotency_key=…)` calls | `attempt_id` and `idempotency_key` both required and separate string fields; different logical identities → different group keys | schema asserts pass; the behaviour call raises `TypeError: … unexpected keyword argument 'stage_idempotency_key'` ×1 |

r5's counterpart guard (g6) proves the *other* half of the same acceptance sentence is already true
today: with no identity input at all, two records differing only in `producer_attempt_id` share one
key — so a GREEN that binds grouping to `producer_attempt_id` would break it.

### 6.2 Guard methods (`ALREADY_PASSES` at base — locked so GREEN cannot regress)

| # | Test method | What it locks | Base result |
| --- | --- | --- | --- |
| g1 | `test_g1_honest_a1_candidate_is_admitted` | positive control: honest A.1-shaped candidate → `ADMITTED`, empty reasons/downgrades, `binding_eligible is False` | ok |
| g2 | `test_g2_original_m8_mutations_reject_deterministically` | the six canonical M-8 mutations → `REJECTED` + expected reason code, no exception | ok |
| g3 | `test_g3_bool_endpoints_reject_deterministically` | `start=True`, `end=True`, `start=True,end=False` → `REJECTED:INTERVAL_ENDPOINTS_NOT_INTEGERS` | ok |
| g4 | `test_g4_cold_list_and_dict_enum_shapes_reject_deterministically` | list/dict shapes for the six closed vocabularies → `REJECTED`, non-empty reasons | ok |
| g5 | `test_g5_precision_container_is_deterministically_non_admitted` | container `precision` → `≠ ADMITTED` with a code (observed `DOWNGRADED:UNRECOGNISED_PRECISION`) | ok |
| g6 | `test_g6_producer_attempt_id_alone_does_not_distinguish_group_keys` | differing `producer_attempt_id` alone → same key | ok |
| g7 | `test_g7_replay_of_an_identical_record_is_group_key_stable` | replay of one record → same key | ok |
| g8 | `test_g8_source_domain_without_deterministic_provenance_downgrades` | source domain w/o recorded deterministic provenance → `DOWNGRADED:EXACTNESS_WITHOUT_RECORDED_DETERMINISTIC_PROVENANCE`, record coerced to `semantic_seconds`/`semantic-window`/`UNCERTAIN`/`NOT_ELIGIBLE`, `original_claim` preserved first-class | ok |
| g9 | `test_g9_invocation_ref_absent_blank_or_null_rejects_deterministically` | absent/`''`/`None` `invocation_ref` → `REJECTED` (already `MISSING_INVOCATION_REF`) | ok |

### 6.3 GREEN interface contract encoded by r3/r4/r5/r8

```
def observation_group_key(producer_kind, invocation_ref, config_digest, input_digests, *,
                          stage_idempotency_key=None) -> str: ...
def validate_candidate(raw, *, stage_idempotency_key=None) -> dict: ...
```

`stage_idempotency_key` is **not** persisted into the A.1 record (schema `additionalProperties:false`;
`tests/gate3/test_schemas.py:9-12` would fail). The single call site is `ingress.py:93`; no existing
test calls either function with a second argument, so the addition is backward-compatible.

## 7. Owned paths actually changed

- `tests/gate3/test_fr05_ingress_constrained.py` (new, 434 lines)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R05-fr05-ingress-constrained.md` (this memo)

Both are inside the assigned writable set. `git status` shows no other change; probes live in `/tmp`;
`PYTHONDONTWRITEBYTECODE=1` was used throughout so no `__pycache__` was created.

## 8. Candidate-B mapping

The M-8 mutation battery is **TEST_ONLY** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:154`;
`FINAL_RECONCILIATION.79b8b526.md:381` "port and extend with Cold list/dict enum cases"). This lane
uses B's mutation *inputs* only, re-expressed against A's canonical `validate_candidate` surface
(B returns `list[str]`; A returns a disposition dict). Candidate B's validator is **REJECT**
(`:155`, reconciliation `:382`) and was not ported: its set-membership tests
(`provider_status not in PROVIDER_STATUSES`, `method_kind not in METHOD_KINDS`) raise `TypeError` on
unhashable list/dict values, which is the opposite of FR-05's requirement. No
`src/gate3_challenger_b/**` or `tests/gate3_challenger_b/**` path was created; no second authority
path is introduced.

## 9. Risks / NOT_OBSERVED

- **RED interface risk (flagged).** r3/r4/r5/r8 encode the identifier `stage_idempotency_key` on
  `observation_group_key`/`validate_candidate` per the controller ruling. If GREEN exposes a different
  name/surface, these four methods will still fail after the behavioural fix, and the root must amend
  the RED module. They are isolatable from the other four RED methods.
- **FR-05 vs FR-10 boundary.** No schema change was made. `schemas/gate3/ingress_candidate.json`
  currently omits A.1's `rank`/`score`; restoring A.1 is FR-10's (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:110`).
- **`rank`/`score` downgrade is unreachable** (F7): `INVOCATION_PROVENANCE_SHAPE` (`ingress.py:20`)
  cannot represent `rank`/`score`, a `method` dict carrying them is silently reduced to the 4-key
  shape, and top-level `rank`/`score` produce `DOWNGRADED:RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE`
  with **no** `invocation_provenance` key emitted at all. Design §6's demotion is therefore not
  implemented. **Not authored as RED** (outside FR-05's literal acceptance clause; L03 G5 says do not
  widen without controller authorization). Recommended owner: root, then either FR-05 GREEN or a new
  authorized item, changing `INVOCATION_PROVENANCE_SHAPE` + `_recorded_provenance` and coordinating
  with FR-10's A.1 restoration.
- **Canonical identity source is currently a literal.** `scripts/run-gate3-suite.sh:34` hard-codes
  `attempt_id='sandbox-linux'` and `idempotency_key='sandbox-linux'`; the canonical logical identity
  is `schemas/gate3/run_manifest.json:23` (`idempotency_key`, required string). FR-08 owns deriving it;
  FR-05 GREEN must merely define the input and thread it. **NOT_OBSERVED:** any real derived
  Stage idempotency key, and any downstream consumer that counts rows inside an observation group
  (grep finds no consumer of `observation_group_key` in `src/` today), so the FR-05 grouping gap has no
  observed runtime consequence yet — severity rests on the acceptance sentence.
- **NOT_OBSERVED:** target-runtime (macOS + FFmpeg) execution; this lane ran pure-Python in-process
  tests only. No network, no provider/model call, no protected media.
- **Pre-existing suite skip.** The unmodified suite reports `OK (skipped=1)`; which test is skipped was
  not investigated (it is present with and without this module, so it is not caused by this lane).
- **`invocation_ref=None` / `''`** are already `REJECTED` (`MISSING_INVOCATION_REF`) — a null/blank
  rejection, distinct from the container-escape defect; locked as g9.

## 10. Handoff

- **Status:** RED authored and empirically verified; committed on `red/R05-fr05-ingress-constrained`.
- **Verdict:** `RED_CONFIRMED`. Focused: `Ran 17 tests … FAILED (failures=35)` — 8 RED methods failing
  for the intended reasons, 9 guards green. Regression: full `tests/gate3` discovery
  `Ran 96 tests … FAILED (failures=35, skipped=1)`; the same discovery without this module is
  `Ran 79 tests … OK (skipped=1)`, so no other module is affected.
- **RED set:** r1 (`invocation_ref` container escape, `TypeError`), r2 (helper not total), r3 (helper
  has no Stage-identity input), r4 (distinct logical idempotency identities collapse), r5 (genuine
  retry collapse is untestable because the input does not exist), r6 (non-mapping `raw` raises), r7
  (malformed top-level `invocation_provenance` ADMITTED into the record, fails A.1), r8 (identity must
  be the run-manifest logical idempotency key, not `producer_attempt_id`).
- **`ALREADY_PASSES`:** g1–g9, including the entire originally-assumed RED list (six M-8 mutations,
  bool endpoints, Cold list/dict enum shapes) — those are guards, not RED.
- **Blockers:** none for authoring. Two decisions for the root: (1) confirm the GREEN interface names
  `stage_idempotency_key` on `observation_group_key`/`validate_candidate` (r3/r4/r5/r8 depend on them);
  (2) dispose of the `rank`/`score` unreachability finding (F7) — memo-only, no RED authored.
- **Recommended next action:** dispatch FR-05 GREEN against this module (after FR-10's A.1 restoration
  if the root prefers to sequence schema work first), then re-run the focused command and full discovery.
