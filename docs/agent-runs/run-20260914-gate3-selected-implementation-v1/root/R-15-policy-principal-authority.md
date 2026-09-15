# R-15 — Production-authorization and principal authority must RESOLVE, not merely look authorized

Run: `run-20260914-gate3-selected-implementation-v1`
Authority: root (Gate-3 selected-candidate implementation orchestrator), bounded remediation
generation 1. Binds lanes L-A (R4), and the wave-3 policy/principal-authority lane.
Base of record: `ec59280` (code substrate `e14ec17`).

This ruling closes FX-5 and FX-6 from certification round 1
(`certification-round-1/memos/C-B-adversarial-falsegreen.md` §5, §6). Both are the **same defect
class as FX-2**: a predicate that inspects the *shape* of a reference and then grants an
*authority* that only a resolved, verified object may grant. R-14 already established the
principle for refinement binding; R-15 extends it to production export authorization (FX-5) and
to principal identity (FX-6).

---

## §R-15.a — The two seams, read from the frozen code

### FX-5 — dangling `policy_decision_ref` authorizes production export
`src/gate3/plan.py` `EditPlanRevision.export_eligible`:

```python
if self.plan_scope!="REAL":return False
ref=self.policy_decision_ref
if not isinstance(ref,str) or not ref.strip():return False
pinned=self.pinned_decisions.get(ref)
if isinstance(pinned,EditorialDecision):return pinned.real_authority_eligible and pinned.fixture_scope is None
return not ref.startswith(_FIXTURE_REF_PREFIXES)          # <-- the defect
```

The final `return` is reached **only when `ref` does not resolve** in `pinned_decisions`. It then
grants export solely because the string does not begin with `fixture:`, `fixture://`, or
`SYNTHETIC_FIXTURE`. Reproduction (round-1 probe 5, attack d):
`EditPlanRevision(..., plan_scope="REAL", policy_decision_ref="policy/does-not-exist")` →
`export_eligible is True`; likewise `"synthetic-fixture/plan/7"` and `"auth://fixture/plan/7"`.
An unresolvable reference — one that names no persisted policy decision anywhere — authorizes
production export. Non-fixture naming is not authorization.

### FX-6 — fixture-addressed principal is real authority
`src/gate3/editorial.py`:

```python
@property
def real_authority_eligible(self):return self.principal_kind=="human" and self.fixture_scope is None
```

`principal_ref` is never consulted. Round-1 probe 5, attack f:
`EditorialDecision("d1","human","fixture://principal/1", <refinement>, 1, "ACCEPT","r",["keep"])`
with **no** `fixture_scope` → `real_authority_eligible is True`, and a `plan_scope="REAL"`
`EditPlanRevision` constructs (enforced at `plan.py:55` via `d.real_authority_eligible`). The
synthetic control in the same suite passes the **identical** `principal_ref="fixture://principal/1"`
and is rejected only because it also declares `fixture_scope="SYNTHETIC_FIXTURE"`. Therefore
`real_authority_eligible` is presently **self-declared**: it is a restatement of the caller's own
`principal_kind` choice, not a property of the principal.

---

## §R-15.b — Binding semantics

1. **Export requires resolution.** A REAL-scoped plan is export-eligible **iff**
   `policy_decision_ref` resolves to a pinned `EditorialDecision` in `pinned_decisions` that is
   itself `real_authority_eligible` with `fixture_scope is None`. The prefix-heuristic fallback is
   **deleted**, not tightened. An unresolvable reference fails closed.
2. **Rationale for resolving into `pinned_decisions`.** The frozen code's own first branch already
   treats `policy_decision_ref` as a key into `pinned_decisions`; that is the only persisted
   policy-decision surface present in this substrate. Requiring resolution therefore adds no new
   concept and invents no policy store. No external policy-decision registry exists in the selected
   candidate, and **this ruling does not authorize creating one** (that would be architecture, not
   remediation).
3. **Fixture naming is necessary but not sufficient.** The `_FIXTURE_REF_PREFIXES` test is retained
   as an *additional* guard (a fixture-prefixed ref can never authorize export even if it somehow
   resolved), never as the authorizing condition.
4. **Real principal authority requires a non-fixture principal identity.** `real_authority_eligible`
   must be false when `principal_ref` is filler- or fixture-addressed, in addition to the existing
   `principal_kind == "human"` and `fixture_scope is None` requirements. `principal_kind` alone is a
   caller declaration and cannot confer authority.
5. **`plan.py` consumption is unchanged in form.** `plan.py:55` keeps consuming
   `d.real_authority_eligible`; fixing the property fixes both the REAL-scope admission and
   `export_eligible`'s resolved branch at once. Do **not** duplicate the principal predicate inside
   `plan.py`.
6. **`export_eligible` must remain falsifiable.** Hard-coding `export_eligible = False` is
   forbidden: an authorized plan with a genuinely pinned real-authority decision must still be
   export-eligible. The honest path must be *demonstrated*, not assumed away.

---

## §R-15.c — The false positive control (root's own independent finding)

`tests/gate3/test_fr11_plan_chain.py::test_control_plan_with_production_authorization_may_be_export_eligible`
(line 373) reads:

```python
plan = self.build_plan(**{parameter: "auth://production/plan/P/1"})
self.assertTrue(plan.export_eligible, ...)
```

`"auth://production/plan/P/1"` is **not** a key of that plan's `pinned_decisions`. The control
therefore asserts exactly the FX-5 exploit, and it asserts it in the `_FIXTURE_REF_PREFIXES`
fallback branch — it passes on frozen code for the same reason the attack passes. Under R-15.b.1
this control's *assertion* is correct in intent (an authorized plan **may** be export-eligible) but
its *construction* is invalid, because it supplies shape rather than a resolved authorization.

Disposition — the control is **re-shaped, not deleted and not weakened**:
the plan must pin a real-authority `EditorialDecision` whose `decision_id` is also used as
`policy_decision_ref`, and only then may `export_eligible` be asserted true. The test must
additionally assert that the *same* plan with the authorization reference made dangling
(`policy_decision_ref` naming no pinned decision) is **not** export-eligible. The name is kept; the
docstring must record that the pre-remediation form asserted the exploit.

This is the second time in this run that a root-level claim of adequate coverage was disproved by
reading the code rather than by trusting the suite; it is recorded as such.

---

## §R-15.d — RED-first requirements

Two permanent regressions, one per defect, each observed failing before the fix:

* **FX-5** (`plan.py`): dangling ref → not export-eligible; fixture-prefixed ref → not
  export-eligible; ref resolving to a non-real-authority or fixture-scoped decision → not
  export-eligible; ref resolving to a genuine pinned real-authority decision → export-eligible
  (positive control, must pass *after* the fix and must not pass by fallback).
* **FX-6** (`editorial.py`): `principal_kind="human"`, `principal_ref="fixture://principal/1"`, no
  `fixture_scope` → `real_authority_eligible is False`, **and** a REAL-scoped plan pinning that
  decision cannot be constructed; a genuine non-fixture human decision remains eligible and
  constructible (positive control).

The FX-6 regression must be demonstrated at **both** levels — the property and the plan
construction — because the property is what `plan.py:55` consumes.

---

## §R-15.e — Scope discipline

In scope: `src/gate3/plan.py` (`export_eligible` only), `src/gate3/editorial.py`
(`real_authority_eligible` only), the re-shaped control, and the new regression module.

Out of scope and not authorized by this ruling: creating a policy-decision store; changing the
`EditorialDecision` field set; changing `principal_kind` enumerations; promoting maturity; any
runtime execution. `plan.py` is owned by lane L-A (FX-2) until it hands off, so the FX-5 change is
serialized behind that lane and may not run concurrently with it.

---

## §R-15.f — What "resolves" means, precisely (root reading of the frozen helpers)

`pinned_decisions` is **keyed by refinement id**, not by `decision_id`. In
`tests/gate3/test_fr11_plan_chain.py`:

```python
decisions = {"r": decision}          # key = refinement id
def human_decision(decision_id="d", refinement_id="r", ...)   # decision_id = "d"
```

and `plan.py`'s own construction loop reads `d=self.pinned_decisions.get(rid)` where `rid` is the
refinement id. Therefore the frozen code's first branch — `pinned=self.pinned_decisions.get(ref)` —
already means "the ref names a **pinned refinement key**".

**Binding resolution rule (do not widen):** `policy_decision_ref` resolves **iff** it is a key of
`pinned_decisions` **and** the value at that key is an `EditorialDecision` that is
`real_authority_eligible` with `fixture_scope is None`.

Do **not** additionally accept a match on `EditorialDecision.decision_id`, and do not scan
`pinned_decisions.values()`. Key lookup is the frozen code's own semantics; adding a second
resolution path would be scope widening invented by remediation. Consequence to record openly in the
lane memo: a re-shaped positive control will read `policy_decision_ref="r"` (a refinement key), which
looks unusual, but it is precisely what the frozen first branch resolves, and it is the **only**
honest path to `export_eligible` in this substrate — which is exactly why R-15.b.6 forbids
hard-coding the property to `False`.

If a lane concludes that this makes `export_eligible` unreachable for any *realistic* production
reference, that is a **finding to report**, not a licence to invent an external policy-decision
registry (R-15.b.2, §R-15.e).
