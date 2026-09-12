# T01 contracts scoped re-review

Run/lane: `run-20260912-issue9` / `T01-rereview`  
Reviewed fix range: `9de52ea..b2ba4a5`  
Prior review: `docs/agent-runs/run-20260912-issue9/lanes/T01-review.md`  
Review mode: scoped review only; no implementation paths changed.  
Effective reviewer requirement: `gpt-5.6-luna` / `medium`.

## Verdict

`REJECTED` — the fix round addresses part of the prior envelope and fixture
feedback, but T01 still does not implement the normative field-level schema
and cross-artifact contract. The same load-bearing blockers remain, with one
additional ID-contract incompatibility visible in the fix.

## Prior findings disposition

### 🔴 Blocker — registered schemas remain generic record envelopes

**NOT ADDRESSED.** The 13 registered files now require a closed five-field
record envelope, but every schema still permits an arbitrary object in
`payload` and uses a generic string for `record_type`. None encodes the
required-field matrix in implementation-spec §9.2 (for example, source
identity fields, policy decision purpose/scope, typed intervals, status
namespaces, finite-number constraints in nested payloads, or per-artifact
foreign-key fields). `validate_record()` therefore accepts a valid envelope
whose payload is `{}` for any artifact and accepts a `policy_decisions` record
with `record_type="source_manifest"`. This is not field-level coverage of all
13 contracts or the required unknown-field/type/status oracle.

Evidence: `b2ba4a5:schemas/gate0/source_manifest.json` and peers all have the
same generic `payload: {"type":"object"}`; `b2ba4a5:src/gate0/contracts/validator.py`
lines 102–115 only applies that schema and the generic envelope.

### 🔴 Blocker — normative cross-artifact FK/cardinality/scope checks remain
vacuous

**NOT ADDRESSED.** `validate_artifact_set()` still checks only an optional
`policy_decision_ids` list supplied through an ad-hoc mapping. An empty `refs`
mapping is accepted, so missing policy references, the single discovery
decision requirement, exact revision scope, allowed artifact types, purpose,
duplicate/per-row decisions, and envelope-to-policy resolution are not
validated. The verifier now exercises one matching and one mismatching list,
which is useful negative-fixture coverage, but it does not make the validator
enforce the v1.1.1 FK contract.

Evidence: `b2ba4a5:src/gate0/contracts/validator.py` lines 74–86 accepts
`validate_artifact_set(ARTIFACT_FILENAMES, {})`; `b2ba4a5:scripts/verify-gate0.py`
lines 38–53 supplies only the ad-hoc policy-ID mapping. The erratum requires
same-candidate policy ownership, exact scope/purpose/decision/allowed types,
and the shared scalar ID across discovery rows and both envelopes.

### 🟡 Important — envelope closure is improved but still under-validates its
typed fields

**PARTIALLY ADDRESSED.** `ArtifactEnvelope` now has the required named fields,
and the validator rejects unknown/missing fields plus several enum and ID
errors. However, `input_artifact_refs` is represented as `tuple[str, ...]` and
validated as a list of strings, while the plan's shared boundary specifies
`tuple[ArtifactRef, ...]` (`artifact_id`, `payload_digest`, `artifact_type`).
The validator also does not enforce schema-version, timestamp, or lowercase
64-hex digest syntax. These gaps prevent this from being a field-complete
typed envelope contract even though the prior five-field shape finding is
resolved.

### 🟡 Important — opaque-ID syntax now contradicts the normative contract

**NEW BREAKAGE.** The fix changes `_ID` to
`^[a-z][a-z0-9]{0,31}_[0-9a-f]{32,64}$`. The normative §9.1 ID syntax is
lowercase ASCII `[a-z0-9][a-z0-9_-]{0,127}`; hyphens, additional underscores,
and non-digest opaque suffixes are legal there. The new implementation makes
the existing malformed-ID test pass, but rejects valid normative IDs such as
`revision_a-b` and `run_1_extra`. If digest-shaped IDs are intended as a
stronger project invariant, that requires a recorded contract ruling and
updates to all schema/plan language, not an unscoped tightening in T01.

### 🟡 Important — mandated pytest RED/GREEN evidence remains unavailable

**NOT ADDRESSED.** The fix memo still records that the exact T01 pytest command
could not run because `python` is absent and `python3` has no pytest module.
Compile/manual checks and the verifier are useful evidence, but they do not
establish the required RED → GREEN → REFACTOR cycle or prove the committed
tests execute. This remains an environment/process blocker for T01 acceptance.

## Checks performed

- Reviewed the complete prior finding list and the complete `9de52ea..b2ba4a5`
  diff, including schemas, validator, identity, verifier, tests, and lane
  memo.
- Confirmed the fix adds a closed generic envelope and a matching/mismatching
  policy-ID verifier fixture.
- Confirmed the generic payload schemas and optional/ad-hoc FK map still allow
  the invalid cases described above by static inspection of the committed
  code.
- No new implementation code was changed by this review.

## Required disposition

Return T01 to implementation. Replace the generic payload placeholders with
the field-level contracts (or an equivalently precise validator), model typed
artifact references, enforce the v1.1.1 discovery FK/cardinality/scope rules
against candidate artifact payloads, reconcile ID syntax with the normative
spec, and preserve a real pytest RED/GREEN/REFACTOR record when the test
dependency is available. Re-review the resulting fix range against this memo.
