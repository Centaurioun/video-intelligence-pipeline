# S1 — human-decision binding contract survey (Root M, read-only)

- Lane: `S1_human_decision`
- Base SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986` (worktree HEAD unchanged; no commits)
- D SHA: `332bce40bae94a636d32e02f82b8467d8ae41645`; merge base `b54f6e2d19cb8b080477669705c115865553034c`
- Verdict: the `decision_class -> disposition/plan_action/requested_modification` coupling **is enforced on current main, in Python only**; the checked-in schema is not validated anywhere.

## 1. What current main enforces (creation)

`create_human_decision` (`src/vip_fvs/human_decision.py:130-154`) builds the payload and calls `_validate_payload`
(`:52-98`): closed 19-key set, non-empty ids, 64-hex digests, `principal_kind == "human"`, fixture/synthetic/model/tool
`principal_ref` refusal, positive-int `target_plan_revision`, `decision_class ∈ {ACCEPT,REJECT,MODIFY}`, non-blank
rationale, `evidence_class == EDITORIAL_INFERENCE`, the decision_class coupling, `accepted_sub_interval_ref` binding,
and `supersedes` shape. The envelope/digest identity checks live in `HumanDecisionArtifact.from_record` (`:106-118`).
Readback adds canonical-bytes enforcement (`:236-237`) and, when `bundle_path` is passed, bundle pin re-resolution plus
`review_status == AWAITING_EDITORIAL_DECISION` / `decision is None` (`:238-246`).

The schema (`schemas/vip_fvs/human_decision.json:18-40`) declares only closure/type/enum/const/minLength/minimum. It has
no `allOf`/`if-then` block.

## 2. Coupling enforcement — where

| Layer | Enforced? | Evidence |
|---|---|---|
| Python `_validate_payload` | YES | `src/vip_fvs/human_decision.py:76-90` |
| JSON schema | NO (no `allOf`) | `schemas/vip_fvs/human_decision.json:34-39` |
| Schema validated at runtime | **NOT_ENFORCED** | zero consumers; `gate3.schema_subset.validate` is imported only by `tests/vip_fvs/unit/test_real_receipt.py:80` and `tests/vip_fvs/unit/test_real_preview_receipt.py:56` for *other* schemas |

Measured: `validate(payload, schema["$defs"]["payload"]) == []` for 9/9 inconsistent
`decision_class`/`disposition`/`plan_action`/`requested_modification` combinations; only `principal_kind`,
`evidence_class`, `target_plan_revision` are schema-rejected.

## 3. Emitted payload keys

`src/vip_fvs/human_decision.py:138-150` emits all 19 fields including `disposition`, `plan_action`,
`requested_modification` (and `supersedes`, `accepted_sub_interval_ref`). `disposition`/`plan_action` are
factory-derived (`:146-147`) and cannot be supplied by the caller.

## 4. Non-awaiting / already-decided bundle

- `create_human_decision`: **no such guard** on main (`:135-137` is only the isinstance check). D adds it at D-`human_decision.py:138-140`.
- `load_human_decision(..., bundle_path=...)`: guard present (`:245-246`).
- Public constructors already reject it (`src/vip_fvs/review_bundle.py:108-109`).
- Residual bypass: `ReviewBundle` has no `__post_init__` (`src/vip_fvs/review_bundle.py:247-250`), so
  `ReviewBundle(payload, digest)` yields an unvalidated bundle. Measured: with `review_status="DECIDED"` or a non-null
  `decision`, `create_human_decision` succeeded with **no error** (fail-open, in-process private constructor only).

## 5. D tests vs current main

- `test_human_decision_schema.py` (D, new): `test_schema_admits_*` passes; `test_schema_rejects_*` **fails 9/12** on main. Only a RED proof for the schema delta.
- D's `test_decision_creation_rejects_bundle_not_awaiting_editorial_decision`: **fails on main as written** — the private
  constructor does not raise, so the asserted `ValueError` never occurs. Needs rebuild to be a real regression.
- Already-mainline and passing: `test_editorial_authority.py`, `test_real_plan_authority.py`,
  `test_real_plan_revision_binding.py`, `test_editorial_resume.py`, existing `test_human_decision.py`.
- Focused run: 79 passed. Baseline `tests/gate3 tests/vip_fvs`: **366 passed** (matches CONTEXT.md).

## 6. Bugs / fail-open paths

- `load_human_decision(path)` without `bundle_path` never binds `accepted_sub_interval_ref` to the reviewed refinement (`:112`, `:238-244`).
- `principal_ref` spoof: prefix test is lowercased but not stripped (`:64-65` vs `:56-58`); `"  fixture:human"` is admitted.
- Supersession is directory-local and in-place replacement always refuses (`:170-181`, `:188-190`).
- `supersedes` self/forward digest admitted at create; fails only at save (`:97-98`, `:181`).
- `real_authority_eligible` on a loaded plan is scope-only (`src/gate3/plan.py:110`); `load_real_plan` drops `fixture_scope` (`src/vip_fvs/real_plan.py:367`). No export leak: `export_eligible` requires `principal_authority_evidence`, which is always `None` (`src/gate3/editorial.py:18-25`, `src/gate3/plan.py:152-160`).

## 7. D delta classification

1. Schema `allOf/if-then` coupling — **REUSABLE_WITH_ADAPTATION** (correct, but no validator loads it; `schema_subset` does support `allOf`/`if`/`then` at `:37-40`).
2. `human_decision.py` bundle-awaiting guard (3 lines) — **REUSABLE_AS_IS** (closes the private-constructor bypass).
3. `test_human_decision_schema.py` — **REUSABLE_WITH_ADAPTATION** (RED until the schema delta lands).
4. D's bundle-awaiting test — **REUSABLE_WITH_ADAPTATION** (body must be rebuilt).
5. `src/gate3/editorial.py` authority surface — **ALREADY_MAINLINE** (`git diff b54f6e2d 332bce40 -- src/gate3/editorial.py` is empty).
6. D-era synthetic->REAL weakening variants — **OBSOLETE** (main is stricter).

## Open question needing adjudication

`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md:341` records **NO DELTA** for
`schemas/vip_fvs/human_decision.json` under Root-G authority, while `root-m/CONTEXT.md:44` lists it in the M writable
surface. If both stand, the schema edit is a PRODUCED_CONTRACT_DELTA requiring explicit owner adjudication.
