# H3-C03 Task 2 Independent Adversarial Review

- Run/lane: `H3-C03-enumeration-task2` / `VERIFY-TASK2-REVIEW-001`
- Base: `83029eaa191839bcd1dcf1bdefdde765239d91ee`
- Product candidate: `e286f58b5d4fd8103d92568fe8910cfa15ec9490`
- Candidate tree: `9417f2fe1c7609b8a2e1b9443fdb391cb6160131`
- Verdict: **NEEDS WORK**
- Review scope: only the frozen spec, `src/vip_fvs/enumeration_contracts.py`, and `tests/vip_fvs/unit/test_enumeration_contracts.py` at the specified candidate.

## Findings

### 🔴 Blocker — Artifact payload/envelope/reference have no closed value types

[src/vip_fvs/enumeration_contracts.py](/Users/yusuf/.codex/worktrees/h3-c03-enumeration-task2-review/video-intelligence-pipeline/src/vip_fvs/enumeration_contracts.py:184) defines the attempt, policy, receipt, producer/issuer registry entries, and revocation records, but the module has no `CompletedEnumerationArtifact`, `EnumerationArtifactEnvelope`, or `EnumerationArtifactRef` type or corresponding validators/digest helpers. The frozen contract requires exact schemas and fields for all three (§3.4, lines 91–98). The attempt/receipt only validate artifact reference as a prefix plus digest equality (lines 227–230, 386–388); they cannot validate the envelope schema/type/attempt binding, payload schema and closed fields, payload digest, result entry count, or entry-set digest against exact `result_entries`.

This leaves a false assurance boundary: a typed attempt/receipt can carry an artifact digest string without this contract module being able to establish that it names the prescribed artifact or payload. It also leaves key enumerator result rules without unit coverage. Add the three closed immutable artifact values, self-excluded/correct envelope and payload digest derivation, and bindings for COMPLETE/EMPTY/non-COMPLETE payloads before treating Task 2 as complete.

Evidence: source declaration inventory (`rg -n '^class |^def ' src/vip_fvs/enumeration_contracts.py`) returned no artifact class/helper; frozen spec exact requirements at lines 91–98.

### 🟡 Suggestion — Configuration digest helpers accept non-map JSON values

[src/vip_fvs/enumeration_contracts.py](/Users/yusuf/.codex/worktrees/h3-c03-enumeration-task2-review/video-intelligence-pipeline/src/vip_fvs/enumeration_contracts.py:625) accepts a `Mapping` annotation but passes the value directly to canonical JSON without a runtime mapping check. The same applies to policy configuration, adapter definition, and view descriptor helpers (lines 629–638). Thus a list/scalar can be successfully committed as `configuration`, `definition`, or `descriptor`, despite the contract specifying full effective configuration/policy maps and full descriptors (§3.2, lines 59–74). Reject non-mappings at these API boundaries; otherwise callers can create syntactically valid digests for values that are outside the declared contract shape.

## Requested attack surface review

- Digest self-reference: attempt, policy, receipt, and revocation `from_dict` paths remove only their own digest field for verification; the golden attempt/policy tests cover this. No generic artifact/envelope path exists, so artifact preimages are unimplemented.
- Empty-list ambiguity and exact empty preimage: good for represented value types. `COMPLETE` count zero requires the fixed legacy digest; `MultiSourceManifest(entries=())` remains rejected in the tested binding path. Test has hard-coded preimage bytes and SHA-256 (`23fccf…ea5ae`).
- Unknown/missing keys, bool-as-int, IDs/timestamps/SHA: closed fields and the sampled typed checks are present. Count checks explicitly reject bool; UUID regex plus UUID parser checks canonical v4; timestamp format/parser and digest regex are strict.
- Scope/view/revision substitution: scope and paired view are bound across attempt/policy/receipt; revision ID is typed on attempt/receipt and cannot be injected into policy. Tuple binding checks exact scope/view/ref/digest and receipt links. The artifact-level links cannot be checked because artifact type is missing.
- Producer-selected issuer fields: producer registry entry is closed against issuer fields. Policy/receipt data values remain syntactically caller-constructible, as expected for value objects; module docstring explicitly says authentication/principal assignment is outside this module. No claim of authenticated issuer origin should be inferred here.
- Non-COMPLETE receipt eligibility: receipt type requires `COMPLETE`; attempt exposes `receipt_eligible` only for `COMPLETE`; binding compares receipt status with attempt state.
- False oracle/independent expected values: tests include literal golden bytes plus literal digests for scope/view, attempt, policy, empty set, and populated legacy manifest. Receipt has a literal expected digest but no literal expected receipt preimage bytes; the test's `_record` helper computes the digest with a separately written `json.dumps` expression, while production digest/body helpers are also asserted. This is partial independent evidence, not wholly serializer-derived, but adding a hard-coded receipt preimage would strengthen detection of body-field/omission regressions.
- Schema immutability: represented dataclasses are frozen and tuple-backed sequence fields are converted/required as tuples. Artifact schemas are absent, so immutability is not established there.
- Populated manifest preservation: implementation delegates to existing `_manifest_body` and `_canonical_manifest_bytes`, validates the supplied manifest digest, and the test pins a populated expected byte string/digest. No manifest schema mutation is visible in scoped files.

## Commands and execution evidence

- `git rev-parse HEAD`: `e286f58b5d4fd8103d92568fe8910cfa15ec9490`
- `git rev-parse HEAD^{tree}`: `9417f2fe1c7609b8a2e1b9443fdb391cb6160131`
- `git diff --stat BASE CANDIDATE -- scoped source/tests`: source + tests, 1,103 insertions; no scoped deletions.
- `rg -n '^class |^def ' src/vip_fvs/enumeration_contracts.py`: confirmed missing artifact types/helpers.
- `python -m pytest -q tests/vip_fvs/unit/test_enumeration_contracts.py`: could not start; `python` command not found.
- `python3 -m pytest -q tests/vip_fvs/unit/test_enumeration_contracts.py`: could not start; `/opt/homebrew/bin/python3` reports `No module named pytest`.

No product files were modified. No Task 3 work was performed.
