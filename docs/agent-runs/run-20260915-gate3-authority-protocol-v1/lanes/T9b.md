# T9b — Narrow mapping digest admission to re-derivable identities (R-P18)

## Identity

| Item | Value |
| --- | --- |
| Run id | `run-20260915-gate3-authority-protocol-v1` |
| Lane id | `T9b` (narrows the mapping-digest admission rule per root ruling **R-P18**) |
| Branch | `authority-lane/T9b` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-lanes/T9b` |
| Base SHA (checked out) | `ea3d34219970aa800e0ab2f8885207c34a2aa91e` |
| Implementation commit | `3b22975257501300ff620daf9ccdf937ff080d12` — `fix(gate3): narrow mapping digest admission to re-derivable identities only (R-P18)` |
| Final HEAD SHA | the commit containing this memo — `docs(gate3): T9b lane memo -- mapping digest narrowing and required negative regressions`; its SHA is reported in the lane handoff because a memo cannot embed the hash of the commit that contains it. |
| Governing plan (read-only) | `docs/superpowers/plans/2026-09-15-gate3-evidence-origin-authority-protocol-implementation.md`, Task 9 (lines ~2095–2289) |
| Binding spec | `docs/superpowers/specs/2026-09-15-gate3-evidence-origin-authority-protocol-design.md` §11, §15.2–§15.6, §26, §28 |
| Python | 3.14 (`python3`) |

## Root ruling implemented

> **R-P18.** `mapping_is_attributable` / `_digest_names_the_artifact` must accept the declared
> `digest` as a re-derivable identity of THIS artifact in **exactly two** forms — and nothing else:
> 1. `declared == mapping_evidence_digest(record)`, **or**
> 2. `declared == sha256(mapping_id)`.
> The third "legacy opaque label" branch (`mapping_id in declared`, a substring test) is REJECTED.

## Deliverables

| Path | Change |
| --- | --- |
| `src/gate3/mapping.py` | **Modified** — `_digest_names_the_artifact` accepts exactly forms (1)/(2); the rejected substring branch and its now-dead `_HEX64`/`_is_hex64` helpers are removed. `_declared_status_agrees`, `mapping_is_attributable`'s full provenance-header requirement, `_as_artifact_record`, `_rebuild_artifact`, `mapping_evidence_digest` semantics are unchanged. |
| `tests/gate3/test_gen3_mapping_authority.py` | **Appended** — `TestR_P18DigestAdmissionIsReDerivableIdentityOnly` (6 required permanent regressions); existing forged-digest control strengthened. |
| `tests/gate3/test_fr12_match_comparability.py` | **Re-shaped** — the two `digest-<mapping_id>` fixture builders now declare a re-derivable identity; every assertion preserved. |
| `tests/gate3/test_gen2_r5_relation_mapping_authority.py` | **Re-shaped** — the `mapping_artifact` fixture builder now declares a re-derivable identity; every assertion preserved. |
| `docs/agent-runs/run-20260915-gate3-authority-protocol-v1/lanes/T9b.md` | this memo |

## 1. `_digest_names_the_artifact` — exact before/after

### Before (base `ea3d342`, three branches)

```python
def _digest_names_the_artifact(record,declared) -> bool:
    """The declared digest must be a re-derivable identity of THIS artifact.

    Three accepted forms, all re-derived here rather than trusted:

    1. the recomputed evidence identity (Spec §15.2/§15.4 — "one digest, not two");
    2. the artifact's identity address ``sha256(mapping_id)`` (§11.1 "Artifact identity") — a
       64-hex content-address claim that does not recompute to (1) is not accepted as an evidence
       identity, it must at least be the address of the artifact it labels;
    3. a legacy opaque label that names the artifact (pre-evidence-identity records, e.g. the
       frozen Gen-2 ``digest-<mapping_id>`` records).  Such a label is never used AS the evidence
       identity: the consumer always emits the recomputed evidence digest.
    """
    evidence=mapping_evidence_digest(record)
    if isinstance(evidence,str) and evidence and declared==evidence:return True
    if _is_hex64(declared):return declared==mapping_identity_address(record.get("mapping_id"))
    mapping_id=record.get("mapping_id")
    return bool(isinstance(mapping_id,str) and mapping_id.strip() and mapping_id in declared)
```

### After (narrowed to exactly two re-derived forms)

```python
def _digest_names_the_artifact(record,declared) -> bool:
    """The declared digest must be a re-derivable identity of THIS artifact.

    Exactly two forms are accepted, and both are RE-DERIVED here rather than trusted:

    1. the recomputed evidence identity ``mapping_evidence_digest(record)`` — the canonical
       projection of this artifact's own transform evidence (Spec §15.2/§15.3; "one digest, not
       two"), which excludes the declared ``digest`` field and the recomputed ``exactness`` token;
       or
    2. the artifact's identity address ``mapping_identity_address(mapping_id)`` =
       ``sha256(mapping_id)`` (Spec §11.1 "Artifact identity").

    Nothing else is accepted.  In particular a declared value that merely CONTAINS the
    ``mapping_id`` — e.g. the pre-evidence-identity ``digest-<mapping_id>`` label — is a
    string-shape heuristic, not an identity, and is refused; so is any 64-hex value that is
    neither form (a forged digest) and any absent/ill-typed value.

    Residual (recorded deliberately, not overclaimed).  Form (2) is an identity ADDRESS, not an
    evidence commitment: an artifact can declare ``sha256(mapping_id)`` and still carry arbitrary
    transform evidence, so this predicate alone does not bind the evidence a consumer relies on.
    The residual is mitigated where the predicate is actually consumed: the FR-12 consumer
    ``_mapping_proof`` independently recomputes the T10/exactness status from the record's own
    transform evidence and always EMITS the recomputed evidence digest (Spec §11.3), so a form-(2)
    artifact cannot license a relation it has not evidenced.  Separately, the frozen production
    producer ``src/gate3/render_adapter.py`` stores the rendered-output BYTE digest in this field,
    which satisfies NEITHER accepted form; that is not a production regression because the render
    chain's mapping is never passed to this consumer (verified by grep), and a later authorized
    epoch may align the producer to emit the evidence projection.
    """
    evidence=mapping_evidence_digest(record)
    if isinstance(evidence,str) and evidence and declared==evidence:return True
    return declared==mapping_identity_address(record.get("mapping_id"))
```

The deleted `_HEX64`/`_is_hex64` helpers had exactly one caller — the rejected branch — so they
became dead and were removed. `mapping_identity_address` already handles non-`str`/empty
`mapping_id` by returning `None`, so the second comparison cannot raise.

## 2. The three fixture-builder corrections

Only these three builders declared `digest-<mapping_id>` (verified by `grep -rn 'digest-' tests/gate3/`
before the change). Each now declares **form (2)** through the production identity helper
`gate3.mapping.mapping_identity_address` (`sha256(mapping_id)`) rather than a hand-computed hash:

| File | Builder | Before | After |
| --- | --- | --- | --- |
| `tests/gate3/test_fr12_match_comparability.py` | `validated_artifact` (provisional placeholder, ~line 113) | `"digest-{}".format(mapping_id)` | `mapping_identity_address(mapping_id)` |
| `tests/gate3/test_fr12_match_comparability.py` | `unvalidated_mapping` (~line 169) | `"digest-{}".format(mapping_id)` | `mapping_identity_address(mapping_id)` |
| `tests/gate3/test_gen2_r5_relation_mapping_authority.py` | `mapping_artifact` (~line 137) | `"digest-{}".format(mapping_id)` | `mapping_identity_address(mapping_id)` |

Notes:

* `validated_artifact` still emits its **final** artifact with `mapping_evidence_digest(provisional)`
  (form (1)); only the placeholder digest handed to the provisional projection input changed. Because
  `digest` is excluded from the evidence projection (§15.4.1), the produced evidence identity is
  byte-identical to before — this was verified by the unchanged positive controls.
* `unvalidated_mapping` deliberately keeps an `unverified` T10 status; its declared form-(2) digest
  makes the control isolate the T10 refusal rather than the identity refusal.
* `honest_mapping_artifact` in `tests/gate3/protocol_fixtures.py` already declared
  `sha256(mapping_id)`, so it required no change (and is untouched — it is another lane's file).
* **Every assertion in both files is preserved**; no assertion was inverted, weakened, skipped or
  removed. `grep -rn 'digest-{}' tests/ src/` is now empty.

## 3. New permanent negative regressions

`tests/gate3/test_gen3_mapping_authority.py` appends
`TestR_P18DigestAdmissionIsReDerivableIdentityOnly`, plus a `_provenance_complete_record` helper that
builds a full-provenance record whose declared digest defaults to the form-(2) identity address. The
class asserts, with specific outcomes:

| Test | Attack / requirement | Outcome asserted |
| --- | --- | --- |
| `test_non_hex_label_merely_containing_the_mapping_id_is_refused` | non-64-hex string merely containing `mapping_id` (`digest-map-rp18`, `prefix-map-rp18-suffix`, `map-rp18`) — the **rejected third branch** | `_mapping_proof` is `None`; `determine_relations` yields `NO_DETERMINATION` with `relations == []` |
| `test_64_hex_digest_that_is_neither_accepted_form_is_refused` | forged 64-hex (`"0"*64`) that is neither evidence identity nor address | `_mapping_proof` is `None`; `NO_DETERMINATION` |
| `test_declared_recomputed_evidence_identity_is_admitted` | form (1): `declared == mapping_evidence_digest(record)`, distinct from the address | proof not `None`, `proof["evidence_digest"] == evidence`; `RELATIONS_RECORDED` + `DUPLICATE` |
| `test_declared_identity_address_is_admitted` | form (2): `declared == sha256(mapping_id)` | proof not `None`, emitted `evidence_digest` is the **recomputed** digest (not the declared address); `RELATIONS_RECORDED` + `DUPLICATE` |
| `test_persisted_exactness_contradicting_recomputation_is_refused` | persisted token `unverified`/`quantized` contradicts a recomputed `exact` (T9 tamper-evidence check retained) | `mapping_is_attributable` False; `_mapping_proof` `None`; `NO_DETERMINATION` |
| `test_valid_identity_with_recomputed_unverified_status_is_still_refused` | full provenance + valid form-(2) identity + agreeing token, but recomputed T10 status `unverified` (no bounded residual) | `mapping_is_attributable` **True** yet `_mapping_proof` `None`; `NO_DETERMINATION` — proves §11.2 (T10 is not replaced) |

The existing `test_artifact_with_forged_digest_is_refused` was strengthened in place: it now also
asserts the forged value is neither accepted form and that `determine_relations` yields
`NO_DETERMINATION`. No `skip`, no `xfail`, no assertion-free branch was added.

### RED proof — the new regression is live against the pre-narrowing rule

Re-ran the new class with `gate3.relations.mapping_is_attributable` monkey-patched to the exact
base-SHA predicate (old three-branch body). Verbatim:

```
test_64_hex_digest_that_is_neither_accepted_form_is_refused ... ok
test_declared_identity_address_is_admitted ... ok
test_declared_recomputed_evidence_identity_is_admitted ... ok
test_non_hex_label_merely_containing_the_mapping_id_is_refused ... FAIL
test_persisted_exactness_contradicting_recomputation_is_refused ... ok
test_valid_identity_with_recomputed_unverified_status_is_still_refused ... ok

======================================================================
FAIL: test_non_hex_label_merely_containing_the_mapping_id_is_refused
----------------------------------------------------------------------
Traceback (most recent call last):
  File ".../tests/gate3/test_gen3_mapping_authority.py", line 129, in test_non_hex_label_merely_containing_the_mapping_id_is_refused
    self.assertIsNone(_mapping_proof(record, A, B), label)
AssertionError: {'mapping_artifact_ref': 'map-rp18', 'mapping_id': 'map-rp18', 'evidence_digest': '05d576c805d7bb0696b0fe4360319ae8f88c7122b95b2bcb012b97529d0ce9db'} is not None : digest-map-rp18

----------------------------------------------------------------------
Ran 6 tests in 0.001s

FAILED (failures=1)
```

i.e. the base-SHA rule admitted the opaque `digest-map-rp18` label (exactly the branch R-P18
rejects); the narrowed rule refuses it.

## 4. Verification (verbatim)

### Command 1 — `PYTHONPATH=src python3 -m unittest tests.gate3.test_gen3_mapping_authority -v`

```
test_artifact_emits_an_unambiguous_reference ... ok
test_honest_artifact_licenses_cross_space_duplicate ... ok
test_adding_provenance_scalars_to_a_bare_dict_is_not_enough ... ok
test_bare_scalar_dict_does_not_license_duplicate ... ok
test_bare_scalar_dict_has_no_mapping_proof ... ok
test_artifact_with_forged_digest_is_refused ... ok
test_same_space_records_need_no_mapping ... ok
test_unverified_status_cannot_authorize_relations ... ok
test_wrong_domain_pair_is_refused ... ok
test_64_hex_digest_that_is_neither_accepted_form_is_refused ... ok
test_declared_identity_address_is_admitted ... ok
test_declared_recomputed_evidence_identity_is_admitted ... ok
test_non_hex_label_merely_containing_the_mapping_id_is_refused ... ok
test_persisted_exactness_contradicting_recomputation_is_refused ... ok
test_valid_identity_with_recomputed_unverified_status_is_still_refused ... ok

----------------------------------------------------------------------
Ran 15 tests in 0.001s

OK
```

### Command 2 — `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr12_match_comparability tests.gate3.test_gen2_r5_relation_mapping_authority -v`

```
----------------------------------------------------------------------
Ran 33 tests in 0.002s

OK
```

### Command 3 — `PYTHONPATH=src python3 -m unittest tests.gate3.test_mapping tests.gate3.test_fx03_t10_exactness tests.gate3.test_fr04_mapping_authority tests.gate3.test_fr13_no_overlap_invariant tests.gate3.test_gen3_attack_origins -v`

```
----------------------------------------------------------------------
Ran 43 tests in 0.004s

OK
```

### Command 4 — identity/digest introspection

```
$ PYTHONPATH=src python3 -c "
from gate3.mapping import MappingArtifact, mapping_evidence_digest, mapping_identity_address
a=MappingArtifact(mapping_id='map-1',artifact_type='mapping_artifact',digest='x'*64,parents=('p',),retention='run',availability='available',hop='source_pts_to_frame',method='identity',params={},validated_sample=(0,1,2),residual=0,producer_attempt_id='att')
print('sha256(mapping_id)=',mapping_identity_address('map-1'))
print('evidence digest =',mapping_evidence_digest(a))
"
sha256(mapping_id)= 63eb55352e04f0450dd59b7032ba0f5575089ff651b1582ede9f078632890256
evidence digest = c1adf260b487e12e6f1811cadb90779595a68cdf900db734e09d24a60cb1207f
```

The two accepted forms for this artifact are visibly distinct from its `'x'*64` declared value, so
that declared value is (correctly) admitted by neither form.

### Supplementary (not required, run because they are direct consumers of the changed predicate)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_relations tests.gate3.test_authority_evidence_identity tests.gate3.test_gen3_matched_authority -v
----------------------------------------------------------------------
Ran 26 tests in 0.095s

OK
```

Full `unittest discover` and `scripts/run-gate3-suite.sh` were **not** run (forbidden in this lane —
machine-global heavy lease). All five verification commands exit `0`.

## 5. The residual, stated precisely (and why it does not replace T10)

* Form (2) `declared == sha256(mapping_id)` is an **identity address**, not an evidence commitment.
  A record can declare it while its `method`/`params`/`validated_sample`/`residual` carry arbitrary
  transform evidence; the digest check alone therefore does **not** bind the transform evidence a
  consumer relies on.
* This is not the same as the rejected substring branch: the address is re-derived from the record's
  own `mapping_id`, it is a fixed 64-hex value with a collision-resistant preimage, and it cannot be
  satisfied by merely embedding the id in an arbitrary label.
* The residual is mitigated **where the predicate is actually consumed**. `_mapping_proof`
  (owned by T10; untouched by this lane) independently recomputes the T10/exactness status via
  `validate_hop` from the record's own transform evidence, and always emits the **recomputed**
  evidence digest (Spec §11.3), so a form-(2) artifact cannot license a relation its evidence does
  not support. The new
  `test_valid_identity_with_recomputed_unverified_status_is_still_refused` asserts exactly this:
  `mapping_is_attributable(record) is True` while `_mapping_proof(record, A, B) is None`.
* Production safety: `src/gate3/render_adapter.py` stores the rendered-output **byte digest** in the
  frozen `MappingArtifact.digest` field, so that artifact satisfies neither accepted form. This is
  not a production regression because `determine_relations`/`_mapping_proof` have **no production
  caller** — verified by `grep -rn 'determine_relations\|_mapping_proof\|mapping_is_attributable' src/`
  (only `src/gate3/relations.py` itself and `gate3/mapping.py` define them; the render chain never
  passes its mapping to them). A later authorized epoch may align the producer to emit the evidence
  projection itself.
* Not overclaimed: this lane does **not** claim the frozen producer now emits the §15.2/§15.3
  projection; it claims only that the admission rule accepts the two re-derivable identities, and
  that T10 recomputation plus the recomputed-evidence emission remain the binding guard.

## 6. No scope widening

* Writable-path budget respected exactly: `src/gate3/mapping.py`,
  `tests/gate3/test_gen3_mapping_authority.py`, `tests/gate3/test_fr12_match_comparability.py`,
  `tests/gate3/test_gen2_r5_relation_mapping_authority.py`, this memo. No other tracked path changed.
* `src/gate3/relations.py` was **read only** and is byte-identical to the base SHA; its
  `_mapping_proof` T10 recomputation (`validate_hop(_MappingEvidence(fields)) not in BINDING_STATUSES`)
  and totality guard are untouched.
* No schema/contract/`docs/architecture`/`docs/gates`/`scripts` edits; no new dependency, no lockfile
  change, no network, no provider/model/cloud call, no RT-01..RT-04 run, no `discover`, no
  `run-gate3-suite.sh`.
* No assertion was deleted, inverted, weakened, skipped or `expectedFailure`-marked. The only
  behavioural change is the narrowing of the two accepted digest forms plus the fixture re-shaping it
  forced. The dead `_HEX64`/`_is_hex64` helpers were removed because their sole caller was the
  rejected branch — a mechanical consequence inside the exclusive file, not a widened scope.
* Commit SHAs: implementation `3b22975257501300ff620daf9ccdf937ff080d12`; memo commit reported in the
  lane handoff.
