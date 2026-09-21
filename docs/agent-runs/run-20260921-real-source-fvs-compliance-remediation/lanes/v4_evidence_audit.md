# V4 evidence-authority audit

## Scope and base

- Lane: `v4-evidence-audit`
- Base: `3c7582ff325115129ad58f7baf9e8da149417f69`
- Product code was not edited.
- Focus: `src/vip_fvs/real_plan.py::_load_authoritative_refinement`, Gate-3 authority API, and the real-plan authority tests.

## Baseline

Command (with the repository's Python 3.14 venv and `PYTHONPATH=src:experiments`):

```text
PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_real_plan_authority.py -q
```

Result: `16 passed in 0.11s`.

The green tests do not exercise recomputation through `gate3.authority.assert_evidence_digest`; they only require equality between the artifact's declared digest and the bundle summary digest.

## Defect 1 — missing Gate-3 evidence-digest recomputation

`_load_authoritative_refinement` (real_plan.py, lines 163–183 at this base) reads the named JSON and checks:

```python
record.get("evidence_digest") == summary.get("evidence_digest")
```

It then calls `_gate3_refinement.is_binding_eligible(record)`. That predicate is explicitly structural/byte-binding eligibility and does not recompute the Gate-3 evidence identity. The authoritative API is `gate3.authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, record)`, which recomputes `evidence_digest(RECORD_KIND_REFINEMENT, record)` over the evidence projection and returns `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` on divergence (authority.py, lines 274–290).

### Reproduction

Starting from the `_bundle()` fixture in `tests/vip_fvs/unit/test_real_plan.py`, I changed only the evidence-bearing `precision` field in the persisted refinement JSON, retained the original declared `evidence_digest`, and invoked `_load_authoritative_refinement(summary)`:

```text
missing-recompute: loader= forged-precision
missing-recompute: authority= Refusal(reason='AUTHORITY_EVIDENCE_DIGEST_MISMATCH', detail='b8340b53228351f63741d6c427924d79744c75bf4df388ced7ba9b8ca90ba554')
```

Thus the loader returns a forged record while the Gate-3 authority API independently refuses it. This is a fail-open authority boundary; a plan can be built from a record whose declared digest is not the digest of its evidence projection.

## Defect 2 — duplicate/substitutable `source_probe` authority

The refinement artifact contains both the Gate-3 refinement evidence envelope (`evidence_artifact_ref` + `evidence_digest`) and a separate source-probe pointer/digest (`source_probe_artifact_ref` + `source_probe_digest`). `_load_authoritative_refinement` validates only the former digest and summary fields. It does not bind or validate the source-probe pointer/digest against the Gate-3 authority API.

The downstream preview verifier independently chooses the probe pointer with:

```python
refinement.get("source_probe_artifact_ref") or refinement.get("evidence_artifact_ref")
```

and `_evidence_facts` validates the selected file against `source_probe_digest` (or falls back to the refinement digest). Therefore the selected probe is a second authority path, separate from the Gate-3 refinement digest.

### Reproduction

After restoring the original refinement evidence fields, I replaced only `source_probe_artifact_ref` and `source_probe_digest` in the persisted refinement JSON with an alternate JSON containing stream `9` and PTS `[999]`, leaving the original refinement `evidence_digest` unchanged. `build_real_edit_plan` accepted the artifact:

```text
duplicate-source-probe: build= 40 {'refinement-1': 'e8fee113a766b8ee27dcdeb9ade5c2e463072f1bd1d97c28c552cf019bb6d9fe'}
duplicate-source-probe: selected_ref= /var/folders/.../alternate-source-probe.json
```

The plan's pinned evidence digest remains the original Gate-3 refinement digest, while the pinned full refinement record points at the alternate probe. This demonstrates duplicate authority rather than a single digest-bound evidence source.

## Findings / remediation boundary

1. Before accepting a refinement, recompute and require `gate3.authority.assert_evidence_digest(gate3.authority.RECORD_KIND_REFINEMENT, record)` to return the declared digest. Do not rely on equality with the bundle summary alone.
2. Establish one authority for source PTS evidence. Either bind the probe bytes/content into the Gate-3 refinement evidence projection and cross-check the source-probe digest/pointer, or remove the duplicate probe selection path and consume only the digest-verified refinement artifact. A bare pointer equality check is insufficient.
3. Add adversarial tests that mutate an evidence-projection field while preserving the declared digest, and that substitute an alternate source-probe artifact while preserving the refinement digest. Both must fail closed before plan construction.

