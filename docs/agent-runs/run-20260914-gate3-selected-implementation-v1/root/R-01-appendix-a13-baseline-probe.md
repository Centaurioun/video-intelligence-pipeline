# Root Probe R-01 — Authoritative Appendix A.13 schema acceptance test on the selected base

**Owner:** Gate-3 root controller (Root Epoch 1)
**Base SHA probed:** `ce4208037ea50c04984562f5e91af4e64a9f2ae2`
**Date:** 2026-09-14
**Status:** ROOT-OBSERVED EVIDENCE (not a lane memo, not authority)

## Why this probe exists

FR-10's acceptance clause requires normative Appendix-A conformance. The normative schema
authority is `Appendix A — Task 26 schema bodies (NORMATIVE; supersedes Task 26's shorthand)` in
`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`. Its §A.13 supplies the
strengthened acceptance test that *replaces the parse-only test*. The root extracted that test
verbatim and ran it against the untouched selected base to establish FR-10's real starting gap,
because the pre-existing `tests/gate3/test_schemas.py` (17 lines) is far weaker than A.13.

## Exact reproduction

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected
mkdir -p /tmp/g3probe/a13/tests && touch /tmp/g3probe/a13/tests/__init__.py
sed -n '8132,8406p' docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md \
  > /tmp/g3probe/a13/tests/test_schemas_a13.py
PYTHONPATH=src python3 -m unittest discover -s /tmp/g3probe/a13/tests -t /tmp/g3probe/a13 \
  -p 'test_*.py' -v
```

The extraction range is the body of the ```` ```python ```` fence opened at line 8131 and closed
at line 8407. The test is byte-identical to the plan text; the root did not edit it.

## Observed result on the unchanged base

`Ran 18 tests ... FAILED (errors=1)` — 17 tests pass, **1 errors**.

```
ERROR: test_representative_RUNTIME_records_conform_to_their_schemas
Traceback (most recent call last):
  File "/tmp/g3probe/a13/tests/test_schemas_a13.py", line 245, in test_representative_RUNTIME_records_conform_to_their_schemas
    prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
                  ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'
```

## Root analysis

### R-01.a — What is already correct (do not "repair" it)

The root separately measured every schema's required-key set against A.13's `EXPECTED_REQUIRED`
table (12 schemas): **0 missing keys, 0 extra keys, `additionalProperties==false` on all 12,
`gate3.*` titles on all 12.** A.13's vocabulary, conditional, `const`-pin, placeholder and
purity checks also all pass. FR-10 is therefore **not** a required-key regression. Any FR-10
writer that "restores" required-key sets is re-doing work that is already correct and must be
rejected as scope invention.

### R-01.b — The genuine FR-10 gap

`src/gate3/prerevision.py:6` declares

```python
class PreRevisionRecord:
    record_id:str; occurrence_ref:str; revision_resolution:str; interval:None=None; ...
```

`revision_resolution` has **no default**, yet `__post_init__` (line 8) *requires* it to equal
`"PENDING"`:

```python
if not self.occurrence_ref or self.revision_resolution!="PENDING": raise ValueError(...)
```

So the only representable value is the constant, the caller must restate it, and the normative
authority's own representative-runtime construction `PreRevisionRecord("pr1",
occurrence_ref="drive://x")` — which A.13 §`test_representative_RUNTIME_records_conform_to_their_schemas`
and §`test_producers_refuse_to_emit_a_record_their_own_schema_rejects` both use — cannot execute.
A.13's companion assertion (`RESOLVED` ⇒ `ValueError`) already holds, so the required change is
exactly a defaulted field, not loosened validation.

### R-01.c — Cross-FR ownership consequence (sequencing decision)

The failing test is **FR-10's acceptance test**, but the file that must change
(`src/gate3/prerevision.py`) is in **FR-11's** affected list. This is a real cross-FR edge that
the contract's §6 dependency list does not name explicitly. Root ruling:

- the fix is assigned to the **FR-11** writer (it owns `prerevision.py`);
- the **FR-10** writer adopts A.13 as its acceptance test and must not edit `prerevision.py`;
- FR-10 therefore records `test_representative_RUNTIME_records_conform_to_their_schemas` as
  GREEN-pending on FR-11, and FR-10 cannot be declared green until FR-11 is integrated.

### R-01.d — Significance beyond FR-10

This is also the first observed instance of a broader pattern the root will watch for: the
selected base is green on its own thin suite (79 tests, B2/B3 above) while being **red against
the normative Appendix-A acceptance test**. Inherited thin-suite green is therefore not evidence
of repair completeness anywhere. Every FR's RED packet must be derived from the normative
authority, not from the existing test surface.

## Non-claims

- No production, test or schema file was modified by this probe.
- This artifact is run evidence. It is not authority and does not itself close FR-10 or FR-11.
- The extracted A.13 test lives only under `/tmp`; it becomes durable only when an FR-10 RED lane
  authors it as a repo test module under the root's D1 rule.
