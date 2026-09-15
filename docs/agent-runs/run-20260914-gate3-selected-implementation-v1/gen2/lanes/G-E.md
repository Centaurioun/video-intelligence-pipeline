# Lane G-E — GREEN writer — Gate-3 gen2 BLOCKER-9 (FR-04 → FR-12 mapping/relation authority)

- **Lane:** G-E (GREEN writer), run `run-20260914-gate3-selected-implementation-v1`, generation 2
- **Branch:** `gen2/G-E`
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/writers/G-E`
- **Base SHA:** `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (verified clean: `git rev-parse HEAD` + empty `git status --short` at start; the generation-2 RED module was planted untracked immediately after, `?? tests/gate3/test_gen2_r5_relation_mapping_authority.py`)
- **Head SHA:** recorded at commit (see Handoff section at the bottom and the final report)
- **Owned write paths touched (only these):** `src/gate3/relations.py`, `tests/gate3/test_gen2_r5_relation_mapping_authority.py` (unmodified, used as the frozen RED oracle), this memo.
- **Repository-wide subagent model policy (AGENTS.md §21):** see `NOT_OBSERVED` below.

---

## 1. Defect closed (BLOCKER-9, root-CONFIRMED)

Root adjudication `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md:250-263` (verbatim):

> `relations.py:26-34` (`_mapping_proof`) accepts any mapping with `reconstruction is False`, a
> non-`None` `residual`, a truthy `validated_sample` and a non-empty reference; it never consults
> `computed_exactness`, `may_support_binding` or `validate_hop`. `relations.py:37-44` (`_licensing_proof`)
> returns the first such mapping without checking that it relates the two compared coordinate spaces.

Consequences (root-reproduced): (a) an FR-04-`unverified` real `MappingArtifact` flips an
incomparable pair from `NO_DETERMINATION` to `RELATIONS_RECORDED` + `DUPLICATE`; (b) an `exact`
validated mapping that relates an unrelated pair does the same; (c) a bare caller `dict` with the
same four truthy fields is accepted identically.

---

## 2. Authority quotes

- **FR-12** — `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:120-124`:
  - Required result: "overlap/duplicate relations require same attributable coordinate space or validated mapping."
  - Acceptance: "numerically equal incompatible-domain intervals cannot become Match relations without proof."
- **FR-04** — `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:72-76`:
  - Required result: "exact/quantized/unverified status is computed from exact-rational transform eligibility and actual sampled round-trip evidence, not caller-declared residuals."
  - Acceptance: "forged zero residual cannot manufacture `exact`."
- **Ordering** — `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:165` (§6): "FR-04 precedes FR-12 and FR-15 mapping use."
- **T10** — `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:318`: "if the residual cannot be bounded, the hop is **`unverified`** and cannot support a binding or a technical `PASS`."
- **FR-04 authority surface consumed** — `src/gate3/mapping.py:150-154`:
  ```
  150:    def computed_exactness(self): return _computed_status(self)
  152:    def may_support_binding(self): return not self.reconstruction and self.computed_exactness in ("exact","quantized")
  154:    def validate_hop(m): return m.computed_exactness if isinstance(m,MappingArtifact) else _computed_status(m)
  ```
  `relations.py` now calls the module-level `validate_hop` (the public FR-04 projection) on a normalized
  evidence view, so the status is always **recomputed** — never read from a caller-declared
  `exactness` token and never taken from a caller-supplied method.
- **A.8 declared domains** — `schemas/gate3/mapping_artifact.json:24-25`:
  `"from_domain"` / `"to_domain"` enum over `semantic_seconds, technical_window, matched_offset,
  source_pts, source_frame, proxy_time, timeline_time, rendered_output`.

---

## 3. Exact predicate implemented

A mapping licenses a cross-space relation between records `a` and `b` **iff all** hold, entirely
fail-closed:

1. `reconstruction is False` (strict identity, bool `False` only);
2. the mapping's FR-04 status **recomputed by `gate3.mapping.validate_hop`** from transform evidence
   (`method`/`params`/`validated_sample`/`residual`/`hop`) is in `("exact","quantized")`;
3. the mapping's declared domain pair — explicit `from_domain`/`to_domain` when present (both must be
   non-empty strings; a partial declaration is malformed), else derived from `hop` — is **set-equal**
   to the two compared records' `time_domain` pair, and those two record domains **DIFFER** (so mere
   intersection with one side is not connection, and same-domain revision/stream mismatches are not
   bridgeable by a hop);
4. type-well-formed `residual` (int, not bool, or `None`), `validated_sample` (list/tuple of ints,
   not bool), `method` ∈ `METHOD_TOKENS`, `params` (dict), `hop` ∈ `HOPS`, and a non-empty string
   reference (`mapping_artifact_ref` or `mapping_id`);
5. any exception (including from a caller object) is contained → refuse (`NO_DETERMINATION`).

The hop→domain map is generic (`HOP_DOMAINS`), so no hop is hardcoded and `timeline_to_rendered`
remains admissible for a genuinely connected pair.

### Before / after (file:line)

| | base `6a38c55` | head (this lane) |
| --- | --- | --- |
| authority core | `src/gate3/relations.py:26-34` `_mapping_proof(m)` — four truthy fields only | `src/gate3/relations.py:145-161` `_mapping_proof(m,a,b)` — predicate above |
| selection | `src/gate3/relations.py:37-44` `_licensing_proof(a,b,mappings)` — first admissible mapping, no space check | `src/gate3/relations.py:163-171` `_licensing_proof` — passes `a`,`b` into `_mapping_proof` |
| FR-04 view | none | `_mapping_fields` `:62-88`, `_transform_evidence_wellformed` `:90-104`, `_MappingEvidence` `:106-112` |
| space check | none | `_record_domain` `:114-121`, `_declared_domains` `:123-134`, `_connects_spaces` `:136-143`, `HOP_DOMAINS` `:37-42` |
| statuses | none | `BINDING_STATUSES=("exact","quantized")` `:35` |

`coordinate_space_key` (`:44-54`) and `determine_relations` (`:173-190`) are unchanged in behaviour;
`determine_relations` still returns `NO_DETERMINATION` when no pair is comparable and never drops
`candidates`.

---

## 4. TDD evidence

### 4.1 BASE RED (verbatim) — before any production edit

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r5_relation_mapping_authority -v`
Base SHA: `6a38c5522ccac6c385bbcd567aa08633c4d94f26` · exit `1`

Verbatim per-test status (14 `FAIL`, 7 `ok`):

```
(a) Two equal intervals in incomparable domains + an ``unverified`` real artifact. ... FAIL
(a) Overlap variant: numeric overlap (0-10 vs 5-15) across incomparable domains. ... FAIL
(a) The artifact *object* itself is at least as unverified as its record. ... FAIL
(b) The mapping names ``source_pts``/``source_frame``; the pair is proxy/timeline. ... FAIL
(b) ``frame_to_proxy`` ends at ``proxy_time`` only; the pair is proxy/timeline. ... FAIL
(b) Both records are ``source_pts``; they differ only by source revision / stream. ... FAIL
(c) Exactly the four legacy truthy fields; no transform evidence, no provenance. ... FAIL
(c) FR-04 acceptance: a declared token is never authority. ... FAIL
Control: a genuinely validated ``frame_to_proxy`` bridging frame↔proxy must still match. ... ok
Control: the ``source_pts_to_frame`` hop must remain admissible (no hardcoded hop). ... ok
Control: the ``proxy_to_timeline`` hop must remain admissible. ... ok
Control: identical spaces need no mapping and still emit a DUPLICATE with a string proof. ... ok
Control: same-space overlap (0-10 vs 5-15) still emits OVERLAP. ... ok
Control: metadata-absent callers keep the single legacy comparable space. ... ok
Control: a ``reconstruction=True`` artifact is already refused (the one real check). ... ok
Adversarial: ``exact`` status and explicit ``from_domain``/``to_domain`` on the wrong pair. ... FAIL
Adversarial: domain-correct ``frame_to_proxy`` whose sample is truthy but unmeasurable. ... FAIL
Adversarial: a dict subclass exposing ``computed_exactness``/``may_support_binding``. ... FAIL
Adversarial: a raising ``may_support_binding()`` must fail closed, not crash. ... FAIL
Adversarial: pair is proxy→timeline, correct hop is ``proxy_to_timeline``. ... FAIL
Adversarial: ``residual=False`` (bool) and ``validated_sample="yes"`` (string). ... FAIL
```

Verbatim summary + representative failure reason (claim (a), test a1):

```
FAIL: test_a1_fr04_unverified_real_artifact_must_not_license_cross_space_duplicate (...)
Traceback (most recent call last):
  File ".../tests/gate3/test_gen2_r5_relation_mapping_authority.py", line 262, in test_a1_...
    assert_no_relation_with(self, out, "a", "b", record["mapping_id"])
  File ".../tests/gate3/test_gen2_r5_relation_mapping_authority.py", line 195, in assert_no_relation_with
    test.assertNotIn(
    ...
AssertionError: ('a', 'b') unexpectedly found in [('a', 'b')] : mapping 'map-r5-a1' licensed a Match relation between incomparable spaces 'a'/'b': [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation', 'coordinate_space': {'mapping_artifact_ref': 'map-r5-a1', 'mapping_id': 'map-r5-a1'}}]

----------------------------------------------------------------------
Ran 21 tests in 0.003s

FAILED (failures=14)
```

RED failed for the intended authority-derived reason on all 14: every failure is a licensing of a
`DUPLICATE` by an inadmissible/non-connecting mapping, and the 7 positive controls passed at base.

### 4.2 GREEN — focused module

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r5_relation_mapping_authority -v`
Result: **`Ran 21 tests ... OK`** (exit `0`), all 21 pass.

### 4.3 Full suite

| tree | command | result |
| --- | --- | --- |
| base `relations.py` (throwaway copy `/tmp/base_src_check`, worktree untouched) | `PYTHONPATH=/tmp/base_src_check python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 507 tests` — **`FAILED (failures=14, skipped=1)`** |
| head (this lane) | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 507 tests` — **`OK (skipped=1)`**, exit `0` |

The 14 base failures are exactly the 14 gen2 RED tests; the fixed tree has zero failures. The single
skip is pre-existing and unrelated: `test_suite_budget.T.test_persisted_evidence_if_present ... skipped
'authoritative runner not executed in this workspace'`.

### 4.4 Broken pre-existing tests

**None.** No pre-existing test fails on the head tree. Judgements for the specifically flagged
high-risk ground, all green and unmodified:

- `tests/gate3/test_fr12_match_comparability.py:233` `test_g_a_mapping_that_is_not_validated_does_not_authorise_a_match` — **ok**. Genuinely-required refusal: the artifact has `residual=None`/empty sample and a `frame_to_proxy` hop that does not connect the compared `proxy_time`/`timeline_time` pair. Judgment: neither (a) nor (b) — correct.
- `:260` `test_i_validated_mapping_permits_a_genuinely_mapped_match` — **ok**. Anti-over-rejection control: `exact` `frame_to_proxy` connecting `source_frame`↔`proxy_time`. Judgment: correct.
- `:280` `test_j_same_coordinate_space_duplicate_still_matches_and_carries_proof` — **ok**. Same-space path, no mapping. Judgment: correct.
- `:291` `test_k_same_coordinate_space_overlap_still_matches` — **ok**. Same-space path. Judgment: correct.
- `tests/gate3/test_relations.py` (whole module) — **ok**. Passes no coordinate metadata; the `"legacy"` shared space is unchanged.
- `tests/gate3/test_fr15_full_chain.py` + `tests/gate3/test_m3_end_to_end.py` — **ok** (31 tests jointly with the above, exit 0). No production caller of `determine_relations` exists in `src/`, so no chain seam consumes the changed helper.

Since no pre-existing assertion failed, the (a) "encoded the closed defect" / (b) "genuine
over-rejection" judgement list is empty. Nothing was weakened, skipped, xfailed or loosened; the
frozen RED module was not edited.

---

## 5. Anti-over-rejection evidence (7 positive controls P1–P7 + extras)

All seven in-module controls pass on GREEN, and an independent probe reproduced the same behaviour:

```
P4 same-space duplicate: DUPLICATE | proof: source_revision_id=revA|stream_index=0|time_domain=source_pts|time_base=[1, 90000]
P5 same-space overlap  : OVERLAP
P6 legacy absent meta  : {'relation': 'OVERLAP', ..., 'coordinate_space': 'legacy'}
P1 frame_to_proxy      : RELATIONS_RECORDED
P2 source_pts_to_frame : RELATIONS_RECORDED
P3 proxy_to_timeline   : RELATIONS_RECORDED
explicit domains (pos): RELATIONS_RECORDED        # timeline_time↔rendered_output, timeline_to_rendered
explicit domains rev  : RELATIONS_RECORDED        # from/to order irrelevant (set-equal)
partial domain decl    : NO_DETERMINATION         # only from_domain declared -> fail closed
unverified artifact    : unverified NO_DETERMINATION
```

- **P1** `frame_to_proxy` (`exact`) still licenses `frame↔proxy`. **P2** `source_pts_to_frame` still
  licenses `source_pts↔source_frame` (no hardcoded hop). **P3** `proxy_to_timeline` still licenses
  `proxy↔timeline`. **P4/P5** same-space duplicate/overlap unchanged (string proof preserved).
  **P6** metadata-absent legacy records still share `"legacy"`. **P7** `reconstruction=True` still
  refused.
- Additional: explicit `from_domain`/`to_domain` on a genuinely connected pair is accepted in either
  declaration order; a partial declaration fails closed; an `unverified` real artifact is refused.
- Blanket refusal of mappings would have failed P1–P3 and did not occur.

---

## 6. Residuals — reported honestly, **NOT closed** and **NOT asserted** by this lane

The R5 residual set is restated verbatim as still-open; this lane does not claim to have closed it:

1. **No production caller of `determine_relations` exists in `src/`.** `grep` over `src/gate3`
   finds only the definition; all callers are tests. FR-12 is therefore enforced only at this
   module's boundary — no runtime chain consumes it, so the defect class is closed for the tested
   interface, not at any production seam. NOT closed here.
2. **`MappingArtifact` cannot emit the schema's `from_domain`/`to_domain`.** `to_record()`
   (`src/gate3/mapping.py:151`) has no such keys and the frozen dataclass has no such fields, so a
   real artifact can only be domain-checked through `hop`. The explicit `from_domain`/`to_domain`
   branch is exercised only by caller-authored dicts. Closing this needs an FR-04/FR-10 data-model
   change outside this lane's ownership. NOT closed here.
3. **No revision/stream identity on the mapping record.** `MappingArtifact` declares no source
   revision or stream. A hop-domain-connected mapping is therefore still licensed between records
   whose `source_revision_id`/`stream_index` differ (e.g. `source_pts` revA ↔ `source_frame` revB),
   because the mapping cannot be checked against revision/stream identity. The adjudicated predicate
   deliberately does not require it; adding it would be un-adjudicated strictness. NOT closed here.
   (Same-domain revision/stream mismatches — the `b3`/`v1` pattern — *are* refused, because the two
   record domains must differ.)
4. Consequence of (2)+(3): a genuinely `exact` `timeline_to_rendered` mapping connecting
   `timeline_time`↔`rendered_output` remains admissible by design (those domains are connected);
   this is required, not a leak, under the adjudicated "no hardcoded hop" predicate.

---

## 7. NOT_OBSERVED

- **Effective child model / reasoning identity:** `NOT_OBSERVED`. This lane ran as a delegated DSH
  session; the harness exposes no effective child model or `reasoning_effort` metadata surface to
  this child, so repository AGENTS.md §21 "Luna Medium" verification could not be performed from
  inside the lane (no per-spawn `model`/`reasoning_effort` override was visible either). Recorded as
  a limitation for the root, not asserted as satisfied.
- **Independent verification:** `NOT_OBSERVED` by construction — this lane is the writer; a separate
  verifier must review the head SHA. No self-report is offered as proof.
- **Runtime/certification matrix (RT-01…RT-04), protected/archive media, providers/models, network
  egress, production export, M3/M4 promotion:** `NOT_OBSERVED` — out of scope and not exercised.
- **`scripts/verify-gate3.py` / authoritative runner:** `NOT_OBSERVED` — not run in this lane; the
  full-suite skip above records the same condition for `test_suite_budget`.

---

## 8. Constraints honoured

- Only the owned paths were written: `src/gate3/relations.py`, this memo; the RED module was read but
  not modified. `schemas/**`, `scripts/**`, `src/gate3/mapping.py` and all pre-existing
  `tests/gate3/test_*.py` are untouched.
- No test weakened/deleted/skipped/xfailed/loosened; no network, providers, models, or real media;
  synthetic in-repo fixtures only; `mapping.py` semantics unchanged.
- Systematic TDD order observed: base RED recorded first (§4.1), then the minimal production change
  (§3), then focused GREEN (§4.2) and full-suite regression (§4.3).
