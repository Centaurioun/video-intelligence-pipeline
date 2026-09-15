# R5-relations — RED verification: relation / mapping authority (BLOCKER-9, FR-12)

| Field | Value |
| --- | --- |
| Lane | `R5-relations` (RED verification lane R5, mapping / relation authority) |
| Generation | gen2 (selected-candidate remediation, generation 2) |
| Branch | `gen2/R5-relations` |
| Base SHA | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (verified `git rev-parse HEAD` at start, clean tree) |
| Head SHA | `da4735d461c98eabf16eb52e96e41d8726911ea2` (this commit; two files only) |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R5-relations` |
| Verdict | **CLAIM R5-A: REPRODUCED** — all three sub-claims reproduce; 14/21 new tests RED at base, 7 positive controls green |

## 1. Method

Code read plus independent execution against the **unfixed base SHA**. Probes used the real entry
point `gate3.relations.determine_relations(records, mappings=None)` with:

- real `gate3.mapping.MappingArtifact` objects projected through their public `to_record()` (the
  record shape the existing `tests/gate3/test_fr12_match_comparability.py` already passes), and
- bare caller-authored `dict`s for the caller-authored variant.

No production code, schema, existing test, or script was modified. Scratched probe scripts lived
outside the worktree (`/tmp/r5_probe.py`, `/tmp/r5_green_sim.py`) and are not committed.

## 2. Governing authority consulted

- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:120-124` — **FR-12 (MAJOR)**.
  `:123` **Required result:** "overlap/duplicate relations require same attributable coordinate
  space or validated mapping." `:124` **Acceptance:** "numerically equal incompatible-domain
  intervals cannot become Match relations without proof."
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:72-76` — **FR-04 (BLOCKER)**.
  `:75` **Required result:** "exact/quantized/unverified status is computed from exact-rational
  transform eligibility and actual sampled round-trip evidence, not caller-declared residuals."
  `:76` **Acceptance:** "forged zero residual cannot manufacture `exact`."
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:165` — **§6 dependency constraints**:
  "FR-04 precedes FR-12 and FR-15 mapping use."
- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:310-322` — **T10
  (FROZEN)**. `:318`: "if the residual cannot be bounded, the hop is **`unverified`** and cannot
  support a binding or a technical `PASS`."
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md:252-263`
  — **BLOCKER-9, root status CONFIRMED**: "`relations.py:26-34` (`_mapping_proof`) accepts any
  mapping with `reconstruction is False`, a non-`None` `residual`, a truthy `validated_sample`
  and a non-empty reference; it never consults `computed_exactness`, `may_support_binding` or
  `validate_hop`. `relations.py:37-44` (`_licensing_proof`) returns the first such mapping without
  checking that it relates the two compared coordinate spaces."

### 2.1 Exact authority text that makes an `unverified` mapping inadmissible for relation authority

> `src/gate3/mapping.py:150` `@property def computed_exactness(self): return _computed_status(self)`
> `src/gate3/mapping.py:152` `def may_support_binding(self): return not self.reconstruction and self.computed_exactness in ("exact","quantized")`
> `src/gate3/mapping.py:154` `def validate_hop(m): return m.computed_exactness if isinstance(m,MappingArtifact) else _computed_status(m)`

An `unverified` hop therefore has `computed_exactness == "unverified"` and
`may_support_binding() is False`, and T10 states it "cannot support a binding". FR-12 requires a
"**validated** mapping", and §6 makes the FR-04 verdict precede FR-12 mapping use. A mapping whose
computed status is `unverified` is exactly the inadmissible case; `relations.py:26-34` reads
neither status field.

### 2.2 Exact base defect (file:line)

`src/gate3/relations.py:26-34`:

```python
def _mapping_proof(m):
    """A validated mapping artifact record may license a cross-space comparison."""
    if not isinstance(m,dict):return None
    if m.get("reconstruction") is not False:return None
    if m.get("residual") is None:return None
    if not m.get("validated_sample"):return None
    ref=m.get("mapping_artifact_ref") or m.get("mapping_id")
    if not isinstance(ref,str) or not ref.strip():return None
    return {"mapping_artifact_ref":ref,"mapping_id":m.get("mapping_id",ref)}
```

`src/gate3/relations.py:37-44`:

```python
def _licensing_proof(a,b,mappings):
    ka=coordinate_space_key(a);kb=coordinate_space_key(b)
    if ka==kb:return ka
    for m in mappings or ():
        proof=_mapping_proof(m)
        if proof is None:continue
        return proof
    return None
```

`_mapping_proof` never reads `exactness`/`computed_exactness`, never calls `may_support_binding()`
or `validate_hop()`, never validates `residual`/`validated_sample` types, and never reads the
mapping's `hop`/`from_domain`/`to_domain`. `_licensing_proof` returns the **first** admitted
mapping without relating it to `a` or `b`.

## 3. Per-sub-claim verdicts

| Sub-claim | Verdict | Minimal reproduction | Base result |
| --- | --- | --- | --- |
| (a) `unverified` real artifact flips `NO_DETERMINATION` → `RELATIONS_RECORDED` + `DUPLICATE` | **REPRODUCED** | `source_pts` vs `source_frame`, equal 0-10, plus a real artifact with `computed_exactness="unverified"`, `may_support_binding()=False` | `NO_DETERMINATION`/`[]` without mapping → `RELATIONS_RECORDED`/`[DUPLICATE]` with it |
| (b) genuinely validated mapping relating an unrelated hop licenses a cross-space `DUPLICATE` | **REPRODUCED** | (i) `source_pts` stream 0 vs stream 1 + validated `source_pts_to_frame`; (ii) `timeline_time` vs `rendered_output` + validated `timeline_to_rendered` | both `RELATIONS_RECORDED`/`[DUPLICATE]` |
| (c) bare caller-authored `dict` with the same four truthy fields is accepted exactly like a validated artifact | **REPRODUCED** | `{"mapping_id":"caller-authored","reconstruction":False,"residual":0,"validated_sample":[7,8]}` | `RELATIONS_RECORDED`/`[DUPLICATE]` citing `caller-authored` |

### (a) exact minimal reproduction

`MappingArtifact("map-unverified","mapping_artifact","digest-...",("parent-digest",),"RETAIN","AVAILABLE",HOP_FRAME_TO_PROXY,"piecewise",{},(0,1),0,"attempt-r5")`

- `artifact.computed_exactness == "unverified"` (transformless `piecewise` ⇒ `_parse` returns
  `None` ⇒ no measurable round trip, `mapping.py:120-133`)
- `artifact.may_support_binding() is False` (`mapping.py:152`)
- `validate_hop(artifact) == "unverified"` (`mapping.py:154`)
- `to_record()["exactness"] == "unverified"`, `["residual"] == 0` (not `None`),
  `["validated_sample"] == [0, 1]` (truthy), `["reconstruction"] is False`
- yet `_mapping_proof` admits it because only those four legacy fields are consulted.

Verbatim probe output (`/tmp/r5_probe.py`, filtered to sub-claim a):

```
CLAIM (a): FR-04-unverified real artifact flips NO_DETERMINATION -> DUPLICATE
  no mapping: determination='NO_DETERMINATION' relations=[]
  artifact.computed_exactness = 'unverified'
  artifact.may_support_binding() = False
  validate_hop(artifact) = 'unverified'
  record['exactness'] = 'unverified'
  record['residual'] = 0  record['validated_sample'] = [0, 1]  record['reconstruction'] = False
  with UNVERIFIED real artifact record: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {'mapping_artifact_ref': 'map-unverified', 'mapping_id': 'map-unverified'})]
```

### (b) exact minimal reproduction

Verbatim probe output (filtered to sub-claim b):

```
CLAIM (b): genuinely validated but UNRELATED hop licenses cross-space DUPLICATE
  no mapping (stream 0 vs 1): determination='NO_DETERMINATION' relations=[]
  artifact.computed_exactness = 'exact'  may_support_binding() = True
  with VALIDATED source_pts_to_frame (relates neither pair's shared space): determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {'mapping_artifact_ref': 'map-pts-to-frame', 'mapping_id': 'map-pts-to-frame'})]
  no mapping (timeline vs rendered): determination='NO_DETERMINATION' relations=[]
  with VALIDATED timeline_to_rendered (relates neither side): determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {'mapping_artifact_ref': 'map-tl-to-rendered', 'mapping_id': 'map-tl-to-rendered'})]
```

The `source_pts_to_frame` artifact is genuinely `exact` (`may_support_binding() is True`), so this
is not the FR-04 weakness — it is pure relation-authority failure: the mapping relates
`source_pts`→`source_frame` while the compared pair is `{source_pts, source_pts}` (differing only
by `stream_index`) / `{timeline_time, rendered_output}`.

### (c) exact minimal reproduction

Verbatim probe output (filtered to sub-claim c):

```
CLAIM (c): bare caller-authored dict with the same four truthy fields
  bare dict = {"mapping_id": "caller-authored", "reconstruction": false, "residual": 0, "validated_sample": [7, 8]}
  with bare caller dict: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {'mapping_artifact_ref': 'caller-authored', 'mapping_id': 'caller-authored'})]
```

A bare caller dict with no transform evidence, no provenance, and no computable exactness is
indistinguishable to `_mapping_proof` from a FR-04-validated record.

## 4. Adversarial variants (R5-authored, beyond the reported claims)

| ID | Variant | Base result |
| --- | --- | --- |
| V1 | `exact` mapping whose declared `from_domain`/`to_domain` = `timeline_time`/`rendered_output`, while records are `source_pts`/`source_frame` (`exactness='exact'`) | **ACCEPTED** → `DUPLICATE` |
| V2 | domain-correct `frame_to_proxy` with `validated_sample=[0]` (truthy but unmeasurable; `computed_exactness='unverified'`, `may_support_binding()` False) | **ACCEPTED** → `DUPLICATE` |
| V3 | `dict` subclass exposing `computed_exactness='unverified'` and `may_support_binding() -> False` | **ACCEPTED** → `DUPLICATE` (attribute API never consulted) |
| V4 | same subclass whose `may_support_binding()` **raises** `RuntimeError` | **ACCEPTED**, no exception propagated ⇒ the method is provably never called |
| V5 | wrong-direction/one-sided hop target: pair `proxy_time`/`timeline_time`, supplied validated `frame_to_proxy` | **ACCEPTED** → `DUPLICATE` |
| V6 | type confusion: `residual=False` (bool), `validated_sample="yes"` (string) | **ACCEPTED** → `DUPLICATE` |
| V7 | forged `exactness="exact"` on a transformless `piecewise` record | **ACCEPTED** → `DUPLICATE` |
| C1 | `reconstruction=True` genuinely-`exact` artifact (negative control) | correctly **REFUSED** → `NO_DETERMINATION` (the only real check present) |

Verbatim probe output (variants):

```
V1 exactness='exact' domains=timeline_time/rendered_output records=source_pts/source_frame
  V1: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-v1'})]
V2 exactness='unverified' may_bind=False sample=[0]
  V2 correct-domain frame_to_proxy, sample=[0]: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-v2'})]
V3a is dict=True may_support_binding()=False
  V3a mimic attr API: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-mimic'})]
  V3b may_support_binding() raises: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-mimic'})]
  -> raising method was NEVER called (no exception propagated)
V4 dict with attribute-mimicking keys: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-v4'})]
V5 exactness='exact' hop=frame_to_proxy (correct hop would be proxy_to_timeline)
  V5 wrong-direction target: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-v5'})]
  V6 bool residual + string sample: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-v6'})]
V7 forged exactness='exact'
  V7 forged exactness on transformless record: determination='RELATIONS_RECORDED' relations=[('DUPLICATE', ['a', 'b'], {... 'map-v7'})]
C1 reconstruction=True may_bind=False record_exactness='exact'
  C1 reconstruction artifact: determination='NO_DETERMINATION' relations=[]
```

## 5. Positive controls (must stay green before and after any GREEN fix)

| ID | Control | Base result |
| --- | --- | --- |
| P1 | validated `frame_to_proxy` genuinely bridging `source_frame`↔`proxy_time` | `DUPLICATE`, cites mapping |
| P2 | validated `source_pts_to_frame` bridging `source_pts`↔`source_frame` | `DUPLICATE`, cites mapping |
| P3 | validated `proxy_to_timeline` bridging `proxy_time`↔`timeline_time` | `DUPLICATE`, cites mapping |
| P4 | same space `source_pts`/`source_pts` equal intervals | `DUPLICATE` + **string** proof naming the shared space |
| P5 | same space overlap 0-10 vs 5-15 | `OVERLAP`, `RELATIONS_RECORDED` |
| P6 | metadata-absent legacy records | `OVERLAP`, proof `"legacy"` |
| P7 | `reconstruction=True` artifact | refused (anti-regression) |

`test_i_validated_mapping_permits_a_genuinely_mapped_match` in
`tests/gate3/test_fr12_match_comparability.py:260-278` was read and its technique reused
(real `MappingArtifact(...).to_record()`, `assert_relation_proof`-style citation check); the file
itself was not modified.

## 6. Exact commands and verbatim observed output

All commands run from the worktree root.

### 6.1 RED module (new), unfixed base

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r5_relation_mapping_authority -v
```

Per-test dispositions (14 FAIL / 7 ok):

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

Summary:

```
----------------------------------------------------------------------
Ran 21 tests in 0.003s

FAILED (failures=14)
```

Verbatim RED failure text (first failure, representative of all 14):

```
FAIL: test_a1_fr04_unverified_real_artifact_must_not_license_cross_space_duplicate
(a) Two equal intervals in incomparable domains + an ``unverified`` real artifact.
----------------------------------------------------------------------
Traceback (most recent call last):
  File ".../tests/gate3/test_gen2_r5_relation_mapping_authority.py", line 262, in test_a1_fr04_unverified_real_artifact_must_not_license_cross_space_duplicate
    assert_no_relation_with(self, out, "a", "b", record["mapping_id"])
  File ".../tests/gate3/test_gen2_r5_relation_mapping_authority.py", line 195, in assert_no_relation_with
    test.assertNotIn(
AssertionError: ('a', 'b') unexpectedly found in [('a', 'b')] : mapping 'map-r5-a1' licensed a Match relation between incomparable spaces 'a'/'b': [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation', 'coordinate_space': {'mapping_artifact_ref': 'map-r5-a1', 'mapping_id': 'map-r5-a1'}}]
```

Verbatim RED failure text for the claim-(b) non-connecting validated mapping (illustrates that
FR-04 validity is not the issue):

```
FAIL: test_b1_validated_mapping_whose_domains_match_neither_record_must_not_license
AssertionError: ('a', 'b') unexpectedly found in [('a', 'b')] : mapping 'map-r5-b1' licensed a Match relation between incomparable spaces 'a'/'b': [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation', 'coordinate_space': {'mapping_artifact_ref': 'map-r5-b1', 'mapping_id': 'map-r5-b1'}}]
```

Verbatim RED failure text for the caller-authored record (claim c):

```
FAIL: test_c1_bare_caller_dict_with_four_truthy_fields_must_not_license
AssertionError: ('a', 'b') unexpectedly found in [('a', 'b')] : mapping 'caller-authored-r5-c1' licensed a Match relation between incomparable spaces 'a'/'b': [{'relation': 'DUPLICATE', 'subjects': ['a', 'b'], 'carrier': 'match_relation', 'coordinate_space': {'mapping_artifact_ref': 'caller-authored-r5-c1', 'mapping_id': 'caller-authored-r5-c1'}}]
```

Full capture: `/tmp/r5/red_verbose.txt` (scratch, not committed).

### 6.2 Neighbour modules unaffected (regression baseline)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr12_match_comparability tests.gate3.test_relations tests.gate3.test_mapping tests.gate3.test_fr04_mapping_authority
----------------------------------------------------------------------
Ran 24 tests in 0.000s

OK
```

Note: `test_fr12_match_comparability.test_g_a_mapping_that_is_not_validated_does_not_authorise_a_match`
passes at base only because its `unvalidated_mapping` sets **both** `residual=None` **and**
`validated_sample=()` — the two legacy filters catch that particular shape. It does not exercise
the BLOCKER-9 shape (`residual=0`, truthy sample, computed `unverified`).

## 7. Fields a correct authority check must consult

An authority-consistent relation-authority predicate must consume, from the mapping record (all
present in `MappingArtifact.to_record()`, `src/gate3/mapping.py:151`):

1. **`exactness`** — the FR-04 **computed** status token (`mapping.py:150`); admissible only when
   `in ("exact", "quantized")`. It must be *recomputed* from `method`/`params`/`validated_sample`/
   `residual`/`hop` when the record is not a trustworthy artifact projection — FR-04 acceptance:
   "forged zero residual cannot manufacture `exact`" (contract `:76`).
2. **`may_support_binding()`** (`mapping.py:152`) and **`validate_hop`** (`mapping.py:154`) — the
   public admissibility surface the existing FR-12 test module already names as the authoritative
   one (`test_fr12_match_comparability.py:28-31`). Both are total functions on
   `MappingArtifact`; `validate_hop` raises `AttributeError` on a plain dict, so a fix that calls
   it for records must project the dict first or wrap it.
3. **`reconstruction is False`** (`mapping.py:152`) — already checked at base; must be retained.
4. **Declared source/target domains** — either explicit `from_domain`/`to_domain`
   (`schemas/gate3/mapping_artifact.json:24-25`) or the `hop` token
   (`mapping.py:4-5`) mapped to its domain pair:
   `source_pts_to_frame`=`source_pts`→`source_frame`, `frame_to_proxy`=`source_frame`→`proxy_time`,
   `proxy_to_timeline`=`proxy_time`→`timeline_time`,
   `timeline_to_rendered`=`timeline_time`→`rendered_output`. The pair must satisfy
   `{space_domain(a), space_domain(b)} == {src, dst}` **and** `space_domain(a) != space_domain(b)`.
   Set equality, not intersection: V5 shows intersection admits a one-sided mapping.
5. **Type well-formedness** of `residual` (`int` or `None`, never `bool`) and `validated_sample`
   (sequence of `int`, length ≥ 2), matching `MappingArtifact.__post_init__`
   (`mapping.py:145-146`) and T10's measurability requirement.

The relevant record key for a relation subject is `time_domain` (the FR-12 comparability surface
used by `coordinate_space_key`, `relations.py:10-23`).

## 8. PROPOSED GREEN DIRECTION (not performed)

> **Not performed.** No production file was edited by this lane. This section is a proposal for
> the GREEN lane / main agent.

### 8.1 Minimal production change

Rewrite `_mapping_proof`/`_licensing_proof` in `src/gate3/relations.py` **only** (one file), plus at
most a small record-projection helper. Suggested predicate:

```python
HOP_DOMAINS = {
    "source_pts_to_frame": ("source_pts", "source_frame"),
    "frame_to_proxy": ("source_frame", "proxy_time"),
    "proxy_to_timeline": ("proxy_time", "timeline_time"),
    "timeline_to_rendered": ("timeline_time", "rendered_output"),
}

def _record_status(m):                     # recompute; never trust a declared token
    residual = m.get("residual"); sample = m.get("validated_sample")
    if residual is not None and not _is_int(residual): return "unverified"
    if not isinstance(sample, (list, tuple)) or len(sample) < 2: return "unverified"
    if not all(_is_int(x) for x in sample): return "unverified"
    if m.get("method") not in METHOD_TOKENS: return "unverified"
    if not isinstance(m.get("params"), dict): return "unverified"
    if m.get("hop") not in HOPS: return "unverified"
    return _computed_status(_View(m))      # or MappingArtifact round-trip when provenance is complete

def _mapping_proof(m, ka_domain, kb_domain):
    if not isinstance(m, dict): return None
    if m.get("reconstruction") is not False: return None
    if _record_status(m) not in ("exact", "quantized"): return None      # <= FR-04 / §6
    src, dst = _declared_domains(m)                                      # from_domain/to_domain else hop
    if ka_domain is None or kb_domain is None or ka_domain == kb_domain: return None
    if {ka_domain, kb_domain} != {src, dst}: return None                 # <= FR-12 connectivity
    ref = m.get("mapping_artifact_ref") or m.get("mapping_id")
    if not isinstance(ref, str) or not ref.strip(): return None
    return {"mapping_artifact_ref": ref, "mapping_id": m.get("mapping_id", ref)}

def _licensing_proof(a, b, mappings):
    ka = coordinate_space_key(a); kb = coordinate_space_key(b)
    if ka == kb: return ka
    ka_domain, kb_domain = a.get("time_domain"), b.get("time_domain")
    for m in mappings or ():
        try: proof = _mapping_proof(m, ka_domain, kb_domain)
        except Exception: proof = None        # fail closed, never crash (V4)
        if proof is not None: return proof
    return None
```

**Exact predicate to require:** `reconstruction is False` **and**
`computed_exactness in ("exact","quantized")` (equivalently `may_support_binding() is True`,
`validate_hop(m) in ("exact","quantized")`) **and** the mapping's declared domain pair equals the
set of the two compared records' `time_domain`s **and** those two domains differ. If the record
type-confuses `residual`/`validated_sample`, or carries no recognized `method`/`hop`, it is
`unverified` (fail-closed).

### 8.2 Files touched by the proposal

- `src/gate3/relations.py` (required).
- Optional: expose a dict-level status recompute from `src/gate3/mapping.py` (do **not** change
  `_computed_status` semantics); the current module already exposes `validate_hop` but it is
  attribute-only.

### 8.3 Over-rejection risk and mitigations

- **Blanket refusal of mappings** would break the genuine mapped matches; guarded by P1, P2, P3
  and the existing `test_fr12_match_comparability.py:260` (`test_i...`). All three hop classes
  (`frame_to_proxy`, `source_pts_to_frame`, `proxy_to_timeline`) are asserted admissible, so a fix
  cannot hardcode one hop.
- **Requiring a `MappingArtifact` instance** would break the existing contract that `mappings`
  accepts `to_record()` **plain dicts** (`test_fr12_match_comparability.py:17-22`). The predicate
  must accept dict records.
- **Trusting `exactness` blindly** would re-open forged-token authority (V7, `test_c2`); the
  predicate must recompute from transform evidence when the record is caller-supplied.
- **Requiring exact set equality** can reject a future composite/chain mapping spanning more than
  one hop; that is why the predicate prefers explicit `from_domain`/`to_domain` when present
  (schema already declares them, `mapping_artifact.json:24-25`) and only falls back to the hop
  pairing. A chain-aware mapping record should be modelled explicitly rather than by intersecting
  hops.
- **Raising `may_support_binding()`** must fail closed, not crash (V4, `test_v4`).

### 8.4 Positive controls run against the proposal (non-gameability check)

I applied the §8.1 predicate to the running process by monkeypatching
`gate3.relations._mapping_proof`/`_licensing_proof` from a scratch script outside the worktree
(`/tmp/r5_green_sim.py`) and re-ran the union of my module, `test_fr12_match_comparability` and
`test_relations`:

```
$ PYTHONPATH=src python3 /tmp/r5_green_sim.py
..................................
----------------------------------------------------------------------
Ran 34 tests in 0.001s

OK
SIMULATED-FIX: GREEN run=34 failures=0 errors=0
```

i.e. all 14 RED assertions flip to pass **and** the 7 positive controls, the 12 existing FR-12
tests and the legacy `test_relations` test stay green — the module is not satisfiable by blanket
refusal, and the proposal is not over-rejecting. (This was a scratch in-process simulation only;
production behaviour is unchanged at the committed head SHA.)

## 9. Files created (exactly two)

1. `tests/gate3/test_gen2_r5_relation_mapping_authority.py` — 21 tests (14 authority-derived RED,
   7 positive controls), permanent, no skip/xfail.
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R5-relations.md` —
   this memo.

No other file was created or modified (`git status --short` at head shows only these two).

## 10. NOT_OBSERVED / limitations

- **NOT_OBSERVED: runtime blast radius.** `grep -rn "determine_relations" src scripts` shows the
  only non-test definitions/callers are `src/gate3/relations.py:47` itself; the defect is currently
  reachable only through the module's public API and its tests — no shipped entry point consumes
  it. The defect is nonetheless authority-real for FR-12/§6.
- **NOT_OBSERVED: `from_domain`/`to_domain` on real artifacts.**
  `schemas/gate3/mapping_artifact.json:24-25` declares them optional, but
  `MappingArtifact.to_record()` (`mapping.py:151`) never emits them and the dataclass
  (`mapping.py:137`) does not accept them. Domain information on a *real* artifact is therefore
  only the `hop` token. V1 exercised the explicit-domain path with a hand-built record because the
  artifact class cannot produce it.
- **NOT_OBSERVED: revision/stream-level relation authority.** The mapping artifact record carries
  no `source_revision_id`/`stream_index` identity, so no predicate over today's record shape can
  decide whether a mapping legitimately bridges `revA`↔`revB` or stream 0↔stream 1. A fix can
  enforce domain connectivity (test_b3) but a hop-consistent mapping between two *different
  revisions* or *streams* that happen to sit in the paired domains would still be admitted. This
  residual gap is **not** asserted as RED (it is not decidable from current authority shapes) and
  needs a schema/artifact extension (source revision + selected stream identity on the mapping
  record) before it can be closed.
- **NOT_OBSERVED: real media/providers/network.** None used; all fixtures are synthetic in-repo
  objects.
- **PARTIALLY_REPRODUCED: none.** All three sub-claims reproduced in full.

## 11. Commit

- Branch `gen2/R5-relations`, base `6a38c5522ccac6c385bbcd567aa08633c4d94f26`, head
  `da4735d461c98eabf16eb52e96e41d8726911ea2` — message
  `gen2(r5): RED relation/mapping authority verification`.
- The recorded head SHA is the commit that introduced the two files. The literal SHA above was
  filled in by one metadata-only amend of that same commit (the only content delta is this SHA
  line), so the branch tip equals it modulo that self-reference; authoritative tip is
  `git rev-parse HEAD` on `gen2/R5-relations`.
